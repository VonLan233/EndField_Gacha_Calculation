"""
生成概率分布图表，供 README 引用。
用法: python generate_charts.py
"""
import sys, os
if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import torch

from config import *
from gpu_simulator import simulate_character_gpu, simulate_combination_gpu

# ── 全局样式 ──
plt.rcParams['font.sans-serif'] = ['Source Han Sans CN', 'Microsoft YaHei', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.dpi'] = 150
plt.rcParams['savefig.bbox'] = 'tight'

COLORS = ['#4C78A8', '#F58518', '#E45756', '#72B7B2', '#54A24B', '#EECA3B', '#B279A2']
CHART_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'charts')
os.makedirs(CHART_DIR, exist_ok=True)

N = 200000
device = 'cuda' if torch.cuda.is_available() else 'cpu'

print(f'设备: {torch.cuda.get_device_name(0) if device == "cuda" else "CPU"}')
print(f'模拟次数: {N:,}')
print()

# ================================================================
# 数据生成
# ================================================================
print('生成角色池数据...')
char_data = {}
for x in range(7):
    tc = x + 1
    paid, wuku = simulate_character_gpu(tc, N, device)
    char_data[x] = paid.numpy().astype(float)
    print(f'  {x}潜: 均值={np.mean(char_data[x]):.0f}, P50={np.median(char_data[x]):.0f}')

print()
print('生成01组合数据...')
paid_c, paid_w, bonus = simulate_combination_gpu(1, 1, N, device)
c01 = paid_c.numpy().astype(float)
w01 = paid_w.numpy().astype(float)
b01 = bonus.numpy().astype(float)

# ================================================================
# 图1: 角色池 CDF (所有潜能)
# ================================================================
print('绘制图1: 角色池累积概率分布...')
fig, ax = plt.subplots(figsize=(10, 6))

for x in range(7):
    arr = char_data[x]
    xs = np.sort(arr)
    ys = np.arange(1, len(xs) + 1) / len(xs) * 100
    label = f'{x}潜 (均值{np.mean(arr):.0f}抽)'
    ax.plot(xs, ys, color=COLORS[x], linewidth=1.8, label=label)

ax.set_xlabel('付费抽数', fontsize=13)
ax.set_ylabel('累积概率 (%)', fontsize=13)
ax.set_title('角色池付费抽数 — 累积概率分布', fontsize=15, fontweight='bold')
ax.set_ylim(0, 105)
ax.set_xlim(0, 700)
ax.yaxis.set_major_locator(mticker.MultipleLocator(10))
ax.grid(True, alpha=0.3)
ax.legend(fontsize=10, loc='lower right')

# 标注关键阈值
ax.axhline(y=50, color='gray', linestyle='--', alpha=0.5, linewidth=0.8)
ax.axhline(y=90, color='gray', linestyle='--', alpha=0.5, linewidth=0.8)
ax.text(680, 51, 'P50', fontsize=9, color='gray', ha='right')
ax.text(680, 91, 'P90', fontsize=9, color='gray', ha='right')

fig.savefig(f'{CHART_DIR}/char_cdf_all.png')
plt.close(fig)
print('  -> charts/char_cdf_all.png')

# ================================================================
# 图2: 01角色池 直方图 (双峰分布)
# ================================================================
print('绘制图2: 01角色池直方图...')
fig, ax = plt.subplots(figsize=(10, 5))

bins = np.arange(0, int(np.max(c01)) + 5, 3)
counts, edges, patches = ax.hist(c01, bins=bins, color=COLORS[0], alpha=0.85,
                                  edgecolor='white', linewidth=0.5, density=True)

# 标注双峰
peak1_x = np.median(c01[c01 <= 70])
peak2_x = np.median(c01[c01 > 100])
ax.axvline(x=np.mean(c01), color=COLORS[1], linestyle='-', linewidth=2,
           label=f'均值 = {np.mean(c01):.0f}抽')
ax.axvline(x=np.median(c01), color=COLORS[2], linestyle='--', linewidth=2,
           label=f'中位数 = {np.median(c01):.0f}抽')

# 标注区间
pct_low = np.mean(c01 <= 70) * 100
pct_high = np.mean(c01 > 100) * 100
ax.annotate(f'软保底集中区\n~{pct_low:.0f}%', xy=(65, max(counts) * 0.85),
            fontsize=11, color=COLORS[0], fontweight='bold', ha='center')
ax.annotate(f'120保底区\n~{pct_high:.0f}%', xy=(104, max(counts) * 0.55),
            fontsize=11, color=COLORS[2], fontweight='bold', ha='center')

ax.set_xlabel('付费抽数', fontsize=13)
ax.set_ylabel('概率密度', fontsize=13)
ax.set_title('目标01 角色池付费抽数分布 — 双峰特征', fontsize=15, fontweight='bold')
ax.legend(fontsize=11)
ax.set_xlim(0, 120)
ax.grid(True, alpha=0.2, axis='y')

fig.savefig(f'{CHART_DIR}/char_01_hist.png')
plt.close(fig)
print('  -> charts/char_01_hist.png')

# ================================================================
# 图3: 01武器池 分布
# ================================================================
print('绘制图3: 01武器池分布...')
fig, ax = plt.subplots(figsize=(8, 5))

claim_vals = np.arange(0, 9)
claim_pcts = [np.mean(w01 == v) * 100 for v in claim_vals]

bars = ax.bar(claim_vals, claim_pcts, color=COLORS[0], alpha=0.85,
              edgecolor='white', linewidth=0.8)

# 高亮双峰
bars[0].set_color(COLORS[4])
bars[0].set_alpha(0.9)
bars[8].set_color(COLORS[2])
bars[8].set_alpha(0.9)

for i, (v, p) in enumerate(zip(claim_vals, claim_pcts)):
    if p > 1:
        ax.text(v, p + 0.8, f'{p:.1f}%', ha='center', fontsize=10, fontweight='bold')

ax.set_xlabel('付费申领次数 (每次=10件武器)', fontsize=13)
ax.set_ylabel('概率 (%)', fontsize=13)
ax.set_title('目标01 武器池付费申领分布 — 双峰特征', fontsize=15, fontweight='bold')
ax.set_xticks(claim_vals)
ax.set_xticklabels(['0\n(白嫖)', '1', '2', '3', '4', '5', '6', '7', '8\n(保底)'])
ax.grid(True, alpha=0.2, axis='y')

ax.annotate('武库配额覆盖', xy=(0, claim_pcts[0]),
            xytext=(1.5, claim_pcts[0] + 3),
            arrowprops=dict(arrowstyle='->', color=COLORS[4]),
            fontsize=10, color=COLORS[4], fontweight='bold')
ax.annotate('8次UP保底', xy=(8, claim_pcts[8]),
            xytext=(6.5, claim_pcts[8] + 3),
            arrowprops=dict(arrowstyle='->', color=COLORS[2]),
            fontsize=10, color=COLORS[2], fontweight='bold')

fig.savefig(f'{CHART_DIR}/weapon_01_dist.png')
plt.close(fig)
print('  -> charts/weapon_01_dist.png')

# ================================================================
# 图4: 期望 vs 中位数 vs P90 对比
# ================================================================
print('绘制图4: 统计量对比...')
fig, ax = plt.subplots(figsize=(10, 6))

potentials = list(range(7))
means = [np.mean(char_data[x]) for x in potentials]
medians = [np.median(char_data[x]) for x in potentials]
p90s = [np.percentile(char_data[x], 90) for x in potentials]
p99s = [np.percentile(char_data[x], 99) for x in potentials]

x_pos = np.arange(7)
w = 0.2

ax.bar(x_pos - 1.5*w, medians, w, label='P50 (中位数)', color=COLORS[4], alpha=0.85)
ax.bar(x_pos - 0.5*w, means, w, label='均值 (期望)', color=COLORS[1], alpha=0.85)
ax.bar(x_pos + 0.5*w, p90s, w, label='P90 (九成线)', color=COLORS[2], alpha=0.85)
ax.bar(x_pos + 1.5*w, p99s, w, label='P99 (极端)', color=COLORS[6], alpha=0.85)

ax.set_xlabel('目标潜能', fontsize=13)
ax.set_ylabel('付费抽数', fontsize=13)
ax.set_title('角色池 — 各统计量随潜能增长的变化', fontsize=15, fontweight='bold')
ax.set_xticks(x_pos)
ax.set_xticklabels([f'{x}潜\n({x+1}份)' for x in potentials])
ax.legend(fontsize=10)
ax.grid(True, alpha=0.2, axis='y')

# 标注差异
for x in potentials:
    diff = means[x] - medians[x]
    if diff > 5:
        mid_y = (means[x] + medians[x]) / 2
        ax.annotate(f'+{diff:.0f}', xy=(x, means[x]), fontsize=8,
                    color=COLORS[1], ha='center', va='bottom')

fig.savefig(f'{CHART_DIR}/stats_comparison.png')
plt.close(fig)
print('  -> charts/stats_comparison.png')

# ================================================================
# 图5: 策略对比 — 资源效率
# ================================================================
print('绘制图5: 资源反哺流向可视化...')
fig, axes = plt.subplots(1, 2, figsize=(12, 5))

# 左图: 武库配额覆盖率 vs 角色潜能
ax = axes[0]
cover_rates = []
for x in range(7):
    pc_x, pw_x, _ = simulate_combination_gpu(x + 1, 1, N, device)
    free_rate = np.mean(pw_x.numpy() == 0) * 100
    cover_rates.append(free_rate)
    print(f'  {x}潜+1武器: 武库白嫖率={free_rate:.1f}%')

ax.bar(range(7), cover_rates, color=COLORS[4], alpha=0.85, edgecolor='white')
for i, r in enumerate(cover_rates):
    ax.text(i, r + 1.5, f'{r:.0f}%', ha='center', fontsize=11, fontweight='bold')
ax.set_xlabel('角色潜能', fontsize=12)
ax.set_ylabel('武器免费覆盖率 (%)', fontsize=12)
ax.set_title('角色潜能 → 武器白嫖率', fontsize=13, fontweight='bold')
ax.set_xticks(range(7))
ax.set_xticklabels([f'{x}潜' for x in range(7)])
ax.set_ylim(0, 110)
ax.grid(True, alpha=0.2, axis='y')

# 右图: 集成配额UP券 vs 武器数
ax = axes[1]
weap_tickets = []
for y in range(1, 6):
    _, _, b = simulate_combination_gpu(1, y, N, device)
    avg_t = np.mean(b.numpy().astype(float))
    weap_tickets.append(avg_t)
    print(f'  0潜+{y}武器: 平均UP券={avg_t:.2f}')

ax.bar(range(1, 6), weap_tickets, color=COLORS[1], alpha=0.85, edgecolor='white')
ax.axhline(y=5, color=COLORS[2], linestyle='--', alpha=0.6, label='上限 5张')
for i, t in enumerate(weap_tickets):
    ax.text(i + 1, t + 0.12, f'{t:.1f}', ha='center', fontsize=11, fontweight='bold')
ax.set_xlabel('武器精炼数', fontsize=12)
ax.set_ylabel('平均UP角色券', fontsize=12)
ax.set_title('武器数 → 集成配额UP角色券', fontsize=13, fontweight='bold')
ax.set_xticks(range(1, 6))
ax.set_ylim(0, 6)
ax.legend(fontsize=10)
ax.grid(True, alpha=0.2, axis='y')

fig.suptitle('资源反哺效应', fontsize=15, fontweight='bold', y=1.02)
fig.tight_layout()
fig.savefig(f'{CHART_DIR}/resource_feedback.png')
plt.close(fig)
print('  -> charts/resource_feedback.png')

print()
print('所有图表已生成。')
