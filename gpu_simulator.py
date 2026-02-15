"""
GPU加速的蒙特卡洛抽卡模拟器 (PyTorch CUDA)
所有N个模拟实例在GPU上并行执行，每步处理一次抽卡/申领。
"""

import torch
from config import *


def simulate_character_gpu(target_copies, n_sims, device='cuda'):
    """
    GPU并行模拟角色池。
    返回: (paid_pulls[N], wuku_quota[N]) 均为CPU tensor
    """
    N = n_sims
    # 状态
    paid = torch.zeros(N, dtype=torch.int32, device=device)
    total = torch.zeros(N, dtype=torch.int32, device=device)
    pity = torch.zeros(N, dtype=torch.int32, device=device)
    pity5 = torch.zeros(N, dtype=torch.int32, device=device)
    up_cop = torch.zeros(N, dtype=torch.int32, device=device)
    up_got120 = torch.zeros(N, dtype=torch.bool, device=device)
    rush_done = torch.zeros(N, dtype=torch.bool, device=device)
    wuku = torch.zeros(N, dtype=torch.float32, device=device)
    baozhang = torch.zeros(N, dtype=torch.float32, device=device)
    free_q = torch.zeros(N, dtype=torch.int32, device=device)

    # 角色背包 [N, total_chars] 用于重复判定
    n_chars = CHAR_POOL_6STAR + CHAR_POOL_5STAR + CHAR_POOL_4STAR  # 22
    inv = torch.zeros(N, n_chars, dtype=torch.int32, device=device)

    active = up_cop < target_copies

    while active.any():
        idx = active.nonzero(as_tuple=True)[0]
        n = idx.shape[0]

        # 免费券 or 付费
        has_free = free_q[idx] > 0
        free_q[idx] -= has_free.int()
        paid[idx] += (~has_free).int()

        total[idx] += 1
        pity[idx] += 1
        pity5[idx] += 1

        # 6★ 概率（含软保底）
        p_pity = pity[idx].float()
        rate6 = torch.clamp(0.008 + torch.clamp(p_pity - 65, min=0) * 0.05, max=1.0)

        # 120保底
        force_up = (~up_got120[idx]) & (total[idx] == 120) & (up_cop[idx] == 0)

        # 判定6★
        r6 = torch.rand(n, device=device)
        is6 = force_up | (pity[idx] >= 80) | (r6 < rate6)

        # --- 处理6★ ---
        pity[idx] = torch.where(is6, torch.zeros_like(pity[idx]), pity[idx])
        pity5[idx] = torch.where(is6, torch.zeros_like(pity5[idx]), pity5[idx])
        wuku[idx] += is6.float() * WUKU_FROM_6STAR

        # UP/非UP判定
        r_up = torch.rand(n, device=device)
        is_up = is6 & (force_up | (r_up < CHAR_UP_RATE))

        # UP角色
        up_cop[idx] += is_up.int()
        up_got120[idx] |= is_up
        # 更新背包 index 0
        inv[idx, 0] += is_up.int()
        # 重复UP 6★ → 保障配额（第2份起）
        baozhang[idx] += (is_up & (inv[idx, 0] >= 2)).float() * BAOZHANG_FROM_DUP_6STAR

        # 非UP 6★
        is_non_up6 = is6 & (~is_up)
        if is_non_up6.any():
            # 随机分配到常驻6★ (index 1..7)
            char_idx = torch.randint(1, CHAR_POOL_6STAR, (n,), device=device)
            # 只对非UP 6★更新
            rows = idx[is_non_up6]
            cols = char_idx[is_non_up6]
            inv[rows, cols] += 1
            dup_mask = inv[rows, cols] >= 2
            baozhang[rows] += dup_mask.float() * BAOZHANG_FROM_DUP_6STAR

        # --- 处理非6★ ---
        not6 = ~is6
        rate5_cond = torch.where(rate6 < 1.0, 0.08 / (1.0 - rate6), torch.zeros_like(rate6))
        force5 = not6 & (pity5[idx] >= CHAR_5STAR_PITY)
        r5 = torch.rand(n, device=device)
        is5 = not6 & (force5 | (r5 < rate5_cond))
        is4 = not6 & (~is5)

        # 5★
        pity5[idx] = torch.where(is5, torch.zeros_like(pity5[idx]), pity5[idx])
        wuku[idx] += is5.float() * WUKU_FROM_5STAR
        if is5.any():
            c5 = torch.randint(0, CHAR_POOL_5STAR, (n,), device=device) + CHAR_POOL_6STAR
            rows5 = idx[is5]
            cols5 = c5[is5]
            inv[rows5, cols5] += 1
            cnt5 = inv[rows5, cols5]
            bz5 = torch.where(cnt5 >= 2,
                               torch.where(cnt5 <= CHAR_MAX_POTENTIAL,
                                           torch.tensor(BAOZHANG_FROM_DUP_5STAR_PRE_MAX, dtype=torch.float32, device=device),
                                           torch.tensor(BAOZHANG_FROM_DUP_5STAR_POST_MAX, dtype=torch.float32, device=device)),
                               torch.zeros(1, dtype=torch.float32, device=device))
            baozhang[rows5] += bz5

        # 4★
        wuku[idx] += is4.float() * WUKU_FROM_4STAR
        if is4.any():
            c4 = torch.randint(0, CHAR_POOL_4STAR, (n,), device=device) + CHAR_POOL_6STAR + CHAR_POOL_5STAR
            rows4 = idx[is4]
            cols4 = c4[is4]
            inv[rows4, cols4] += 1
            cnt4 = inv[rows4, cols4]
            bz4 = torch.where(cnt4 > CHAR_4STAR_MAX_POTENTIAL,
                               torch.tensor(BAOZHANG_FROM_DUP_4STAR_POST_MAX, dtype=torch.float32, device=device),
                               torch.zeros(1, dtype=torch.float32, device=device))
            baozhang[rows4] += bz4

        # 240抽信物
        milestone240 = (total[idx] > 0) & (total[idx] % CHAR_TOKEN_MILESTONE == 0)
        up_cop[idx] += milestone240.int()

        # 保障配额 → 免费券
        new_tix = (baozhang[idx] / BAOZHANG_PER_TICKET).int()
        free_q[idx] += new_tix
        baozhang[idx] -= new_tix.float() * BAOZHANG_PER_TICKET

        # 加急招募（简化：total达到30时，10次独立抽取）
        rush_trigger = (~rush_done[idx]) & (total[idx] >= CHAR_RUSH_TRIGGER)
        if rush_trigger.any():
            rush_rows = idx[rush_trigger]
            nr = rush_rows.shape[0]
            rush_done[rush_rows] = True
            # 10次抽取，基础概率，不影响保底
            for _ in range(CHAR_RUSH_PULLS):
                rr6 = torch.rand(nr, device=device)
                rush_is6 = rr6 < CHAR_RATE_6STAR
                rr_up = torch.rand(nr, device=device)
                rush_is_up = rush_is6 & (rr_up < CHAR_UP_RATE)
                up_cop[rush_rows] += rush_is_up.int()
                up_got120[rush_rows] |= rush_is_up
                wuku[rush_rows] += rush_is6.float() * WUKU_FROM_6STAR
                wuku[rush_rows] += (~rush_is6).float() * (WUKU_FROM_5STAR * 0.08 + WUKU_FROM_4STAR * 0.912)
                # 简化：rush的保障配额忽略（影响极小）

        active = up_cop < target_copies

    return paid.cpu(), wuku.cpu()


def simulate_weapon_gpu(target_up, n_sims, max_claims_per_sim, has_milestones, device='cuda'):
    """
    GPU并行模拟武器池。
    max_claims_per_sim: int 或 tensor[N] 限制每个模拟的最大申领数
    返回: (claims_used[N], up_obtained[N], jicheng[N]) CPU tensors
    """
    N = n_sims
    claims = torch.zeros(N, dtype=torch.int32, device=device)
    up_w = torch.zeros(N, dtype=torch.int32, device=device)
    w_since6 = torch.zeros(N, dtype=torch.int32, device=device)
    claims_no_up = torch.zeros(N, dtype=torch.int32, device=device)
    up_guar_used = torch.zeros(N, dtype=torch.bool, device=device)
    jicheng = torch.zeros(N, dtype=torch.float32, device=device)

    if isinstance(max_claims_per_sim, int):
        max_claims = torch.full((N,), max_claims_per_sim, dtype=torch.int32, device=device)
    else:
        max_claims = max_claims_per_sim.to(device)

    target = target_up
    active = (up_w < target) & (claims < max_claims)

    while active.any():
        idx = active.nonzero(as_tuple=True)[0]
        n = idx.shape[0]
        claims[idx] += 1

        got_up_claim = torch.zeros(n, dtype=torch.bool, device=device)
        got_5plus = torch.zeros(n, dtype=torch.bool, device=device)

        # 10件武器
        for w in range(WEAPON_CLAIM_SIZE):
            still_need = up_w[idx] < target
            w_since6[idx] += still_need.int()

            r6 = torch.rand(n, device=device)
            force6 = w_since6[idx] >= WEAPON_6STAR_PITY
            is6 = still_need & (force6 | (r6 < WEAPON_RATE_6STAR))

            w_since6[idx] = torch.where(is6, torch.zeros_like(w_since6[idx]), w_since6[idx])
            jicheng[idx] += is6.float() * JICHENG_FROM_6STAR_WEAPON
            got_5plus |= is6

            r_up = torch.rand(n, device=device)
            is_up = is6 & (r_up < WEAPON_UP_RATE)
            up_w[idx] += is_up.int()
            got_up_claim |= is_up

            # 5★
            r5 = torch.rand(n, device=device)
            is5 = still_need & (~is6) & (r5 < WEAPON_RATE_5STAR / (1.0 - WEAPON_RATE_6STAR))
            jicheng[idx] += is5.float() * JICHENG_FROM_5STAR_WEAPON
            got_5plus |= is5

        # 5★保底
        no5 = ~got_5plus
        jicheng[idx] += no5.float() * JICHENG_FROM_5STAR_WEAPON

        # UP 6★保底（8次申领）
        claims_no_up[idx] = torch.where(got_up_claim,
                                         torch.zeros_like(claims_no_up[idx]),
                                         claims_no_up[idx] + 1)
        trigger_guar = ((~up_guar_used[idx])
                        & (claims_no_up[idx] >= WEAPON_UP_GUARANTEE_CLAIMS)
                        & (up_w[idx] < target))
        up_w[idx] += trigger_guar.int()
        up_guar_used[idx] |= trigger_guar
        claims_no_up[idx] = torch.where(trigger_guar,
                                         torch.zeros_like(claims_no_up[idx]),
                                         claims_no_up[idx])

        # 里程碑（仅主池）
        if has_milestones:
            c = claims[idx]
            is_ms = ((c >= WEAPON_MILESTONE_FIRST)
                     & ((c - WEAPON_MILESTONE_FIRST) % WEAPON_MILESTONE_INTERVAL == 0)
                     & (up_w[idx] < target))
            up_w[idx] += is_ms.int()

        active = (up_w < target) & (claims < max_claims)

    return claims.cpu(), up_w.cpu(), jicheng.cpu()


def simulate_combination_gpu(target_char, target_weap, n_sims, device='cuda'):
    """
    GPU并行模拟完整组合。
    返回: (paid_char[N], paid_weap[N], bonus_tickets[N]) CPU tensors
    """
    N = n_sims

    # 角色池
    if target_char > 0:
        paid_char, wuku = simulate_character_gpu(target_char, N, device)
    else:
        paid_char = torch.zeros(N, dtype=torch.int32)
        wuku = torch.zeros(N, dtype=torch.float32)

    paid_weap = torch.zeros(N, dtype=torch.int32)
    total_jicheng = torch.zeros(N, dtype=torch.float32)

    if target_weap > 0:
        remaining = torch.full((N,), target_weap, dtype=torch.int32)

        # 武库配额独立池
        free_claims = (wuku / WUKU_PER_WEAPON_CLAIM).int()
        has_free = free_claims > 0
        if has_free.any():
            _, up_free, ji_free = simulate_weapon_gpu(
                target_weap, N, free_claims, has_milestones=False, device=device
            )
            remaining -= up_free
            total_jicheng += ji_free

        # 主武器池（付费）
        need_paid = remaining > 0
        if need_paid.any():
            claims_p, _, ji_paid = simulate_weapon_gpu(
                target_weap, N,
                torch.where(need_paid, torch.tensor(9999, dtype=torch.int32),
                           torch.zeros(N, dtype=torch.int32)),
                has_milestones=True, device=device
            )
            # 只计需要付费的
            paid_weap = claims_p * need_paid.int()
            total_jicheng += ji_paid

    bonus = torch.clamp(total_jicheng.int() // JICHENG_PER_UP_TICKET,
                         max=JICHENG_UP_TICKET_LIMIT)

    return paid_char, paid_weap, bonus
