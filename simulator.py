import random
from config import *


def _rush_recruitment(char_copies):
    """
    模拟加急招募的10次免费抽。
    不影响保底计数，保底5★+。
    返回产出的资源和UP角色数。
    """
    wuku = 0
    baozhang = 0
    up_count = 0
    got_5star_plus = False

    for i in range(CHAR_RUSH_PULLS):
        force_5star = (i == CHAR_RUSH_PULLS - 1 and not got_5star_plus)

        is_6star = random.random() < CHAR_RATE_6STAR
        if is_6star:
            got_5star_plus = True
            wuku += WUKU_FROM_6STAR
            is_up = random.random() < CHAR_UP_RATE
            if is_up:
                up_count += 1
                char_copies[0] += 1
                if char_copies[0] >= 2:
                    baozhang += BAOZHANG_FROM_DUP_6STAR
            else:
                idx = random.randint(1, CHAR_POOL_6STAR - 1)
                char_copies[idx] += 1
                if char_copies[idx] >= 2:
                    baozhang += BAOZHANG_FROM_DUP_6STAR
        elif force_5star or random.random() < CHAR_RATE_5STAR / (1.0 - CHAR_RATE_6STAR):
            got_5star_plus = True
            wuku += WUKU_FROM_5STAR
            idx = CHAR_POOL_6STAR + random.randint(0, CHAR_POOL_5STAR - 1)
            char_copies[idx] += 1
            if char_copies[idx] >= 2:
                if char_copies[idx] <= CHAR_MAX_POTENTIAL:
                    baozhang += BAOZHANG_FROM_DUP_5STAR_PRE_MAX
                else:
                    baozhang += BAOZHANG_FROM_DUP_5STAR_POST_MAX
        else:
            wuku += WUKU_FROM_4STAR
            idx = CHAR_POOL_6STAR + CHAR_POOL_5STAR + random.randint(0, CHAR_POOL_4STAR - 1)
            char_copies[idx] += 1
            if char_copies[idx] > CHAR_4STAR_MAX_POTENTIAL:
                baozhang += BAOZHANG_FROM_DUP_4STAR_POST_MAX

    return wuku, baozhang, up_count


def simulate_character(target_copies):
    """
    模拟角色池抽卡，直到获得 target_copies 份UP角色。
    target_copies: 需要的UP角色总份数（0潜=1份，6潜=7份）

    返回: (paid_pulls, wuku_quota)
    """
    paid_pulls = 0
    total_pulls = 0           # 含免费券，不含加急招募
    pity_counter = 0          # 距上次6★的抽数
    pity_5star = 0            # 距上次5★+的抽数
    up_copies = 0
    up_obtained_120 = False   # 是否已获得过UP角色（120保底条件）
    rush_used = False

    wuku_quota = 0
    baozhang_quota = 0
    free_pull_queue = 0

    # 跟踪各角色已获份数：6★ [0]=UP [1..7]=常驻; 5★ [8..16]; 4★ [17..21]
    char_copies = [0] * (CHAR_POOL_6STAR + CHAR_POOL_5STAR + CHAR_POOL_4STAR)

    while up_copies < target_copies:
        # 使用免费券或付费抽
        if free_pull_queue > 0:
            free_pull_queue -= 1
        else:
            paid_pulls += 1

        total_pulls += 1
        pity_counter += 1
        pity_5star += 1

        # 计算6★概率（含软保底）
        rate_6 = CHAR_RATE_6STAR
        if pity_counter > CHAR_SOFT_PITY_START:
            rate_6 += (pity_counter - CHAR_SOFT_PITY_START) * CHAR_SOFT_PITY_INCREASE
        rate_6 = min(rate_6, 1.0)

        # 120保底：在第120抽时，若从未获得UP角色，强制给UP 6★
        force_up_6star = (not up_obtained_120
                          and total_pulls == CHAR_UP_GUARANTEE
                          and up_copies == 0)

        # 判定是否出6★
        is_6star = (force_up_6star
                    or pity_counter >= CHAR_HARD_PITY
                    or random.random() < rate_6)

        if is_6star:
            pity_counter = 0
            pity_5star = 0
            wuku_quota += WUKU_FROM_6STAR

            # 判定UP/非UP
            if force_up_6star:
                is_up = True
            else:
                is_up = random.random() < CHAR_UP_RATE

            if is_up:
                up_copies += 1
                up_obtained_120 = True
                char_copies[0] += 1
                if char_copies[0] >= 2:
                    baozhang_quota += BAOZHANG_FROM_DUP_6STAR
            else:
                idx = random.randint(1, CHAR_POOL_6STAR - 1)
                char_copies[idx] += 1
                if char_copies[idx] >= 2:
                    baozhang_quota += BAOZHANG_FROM_DUP_6STAR
        else:
            # 5★保底检查
            rate_5_cond = CHAR_RATE_5STAR / (1.0 - rate_6) if rate_6 < 1.0 else 0
            force_5star = pity_5star >= CHAR_5STAR_PITY

            if force_5star or random.random() < rate_5_cond:
                pity_5star = 0
                wuku_quota += WUKU_FROM_5STAR
                idx = CHAR_POOL_6STAR + random.randint(0, CHAR_POOL_5STAR - 1)
                char_copies[idx] += 1
                if char_copies[idx] >= 2:
                    if char_copies[idx] <= CHAR_MAX_POTENTIAL:
                        baozhang_quota += BAOZHANG_FROM_DUP_5STAR_PRE_MAX
                    else:
                        baozhang_quota += BAOZHANG_FROM_DUP_5STAR_POST_MAX
            else:
                wuku_quota += WUKU_FROM_4STAR
                idx = (CHAR_POOL_6STAR + CHAR_POOL_5STAR
                       + random.randint(0, CHAR_POOL_4STAR - 1))
                char_copies[idx] += 1
                if char_copies[idx] > CHAR_4STAR_MAX_POTENTIAL:
                    baozhang_quota += BAOZHANG_FROM_DUP_4STAR_POST_MAX

        # 240抽信物里程碑
        if total_pulls % CHAR_TOKEN_MILESTONE == 0:
            up_copies += 1
            if up_copies >= target_copies:
                break

        # 保障配额 → 免费券
        if baozhang_quota >= BAOZHANG_PER_TICKET:
            new_tickets = baozhang_quota // BAOZHANG_PER_TICKET
            free_pull_queue += new_tickets
            baozhang_quota %= BAOZHANG_PER_TICKET

        # 加急招募检查（total_pulls达到30后触发，一次性）
        if not rush_used and total_pulls >= CHAR_RUSH_TRIGGER:
            rush_used = True
            rush_wuku, rush_baozhang, rush_up = _rush_recruitment(char_copies)
            wuku_quota += rush_wuku
            baozhang_quota += rush_baozhang
            up_copies += rush_up
            if rush_up > 0:
                up_obtained_120 = True
            if up_copies >= target_copies:
                break
            if baozhang_quota >= BAOZHANG_PER_TICKET:
                new_tickets = baozhang_quota // BAOZHANG_PER_TICKET
                free_pull_queue += new_tickets
                baozhang_quota %= BAOZHANG_PER_TICKET

    return paid_pulls, wuku_quota


def simulate_weapon_pool(target_up_weapons, total_claims_allowed, has_milestones):
    """
    模拟一个武器池的申领过程。

    参数:
      target_up_weapons: 需要获得的UP武器数
      total_claims_allowed: 最大可用申领次数（独立池=有限, 主池=极大值）
      has_milestones: 是否有里程碑奖励（主池有，独立池无）

    返回: (claims_used, up_weapons_obtained, jicheng_quota)
    """
    claims_used = 0
    up_weapons = 0
    weapons_since_6star = 0
    claims_without_up_6star = 0
    up_guarantee_used = False
    jicheng_quota = 0

    while up_weapons < target_up_weapons and claims_used < total_claims_allowed:
        claims_used += 1
        got_up_in_claim = False
        got_5star_in_claim = False

        for w in range(WEAPON_CLAIM_SIZE):
            if up_weapons >= target_up_weapons:
                break

            weapons_since_6star += 1

            # 6★判定（含40件循环硬保底）
            force_6star = weapons_since_6star >= WEAPON_6STAR_PITY
            is_6star = force_6star or random.random() < WEAPON_RATE_6STAR

            if is_6star:
                weapons_since_6star = 0
                jicheng_quota += JICHENG_FROM_6STAR_WEAPON
                got_5star_in_claim = True

                is_up = random.random() < WEAPON_UP_RATE
                if is_up:
                    up_weapons += 1
                    got_up_in_claim = True
            elif random.random() < WEAPON_RATE_5STAR / (1.0 - WEAPON_RATE_6STAR):
                jicheng_quota += JICHENG_FROM_5STAR_WEAPON
                got_5star_in_claim = True

        # 每次申领保底5★+
        if not got_5star_in_claim:
            jicheng_quota += JICHENG_FROM_5STAR_WEAPON

        # UP 6★保底（8次申领无UP → 强制，仅一次）
        if got_up_in_claim:
            claims_without_up_6star = 0
        else:
            claims_without_up_6star += 1

        if (not up_guarantee_used
                and claims_without_up_6star >= WEAPON_UP_GUARANTEE_CLAIMS
                and up_weapons < target_up_weapons):
            up_weapons += 1
            up_guarantee_used = True
            claims_without_up_6star = 0

        # 里程碑检查（仅主池，第18/34/50/66/82...次申领给UP武器）
        if has_milestones and up_weapons < target_up_weapons:
            if (claims_used >= WEAPON_MILESTONE_FIRST
                    and (claims_used - WEAPON_MILESTONE_FIRST) % WEAPON_MILESTONE_INTERVAL == 0):
                up_weapons += 1

    return claims_used, up_weapons, jicheng_quota


def simulate_combination(target_char_copies, target_weapons):
    """
    模拟一次完整的组合抽卡过程。

    参数:
      target_char_copies: UP角色需要份数（0潜=1, 6潜=7）
      target_weapons: UP武器需要份数（0-5）

    返回: (paid_char_pulls, paid_weapon_claims, bonus_char_tickets)
    """
    # 角色池
    if target_char_copies > 0:
        paid_char_pulls, wuku_quota = simulate_character(target_char_copies)
    else:
        paid_char_pulls = 0
        wuku_quota = 0

    paid_weapon_claims = 0
    total_jicheng = 0

    if target_weapons > 0:
        remaining_weapons = target_weapons

        # 武库配额独立池（免费）
        free_claims = wuku_quota // WUKU_PER_WEAPON_CLAIM
        if free_claims > 0:
            _, up_from_free, jicheng_free = simulate_weapon_pool(
                remaining_weapons, free_claims, has_milestones=False
            )
            remaining_weapons -= up_from_free
            total_jicheng += jicheng_free

        # 主武器池（付费）
        if remaining_weapons > 0:
            claims_used, _, jicheng_paid = simulate_weapon_pool(
                remaining_weapons, 999999, has_milestones=True
            )
            paid_weapon_claims = claims_used
            total_jicheng += jicheng_paid

    # 集成配额 → UP角色券
    bonus_char_tickets = min(total_jicheng // JICHENG_PER_UP_TICKET,
                             JICHENG_UP_TICKET_LIMIT)

    return paid_char_pulls, paid_weapon_claims, bonus_char_tickets
