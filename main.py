"""
明日方舟：终末地 卡池出货概率分布计算器
Arknights: Endfield Gacha Probability Calculator
GPU加速版 (PyTorch CUDA)

用法: python main.py
"""

import sys
import os
import time
import csv

if sys.platform == 'win32':
    sys.stdout.reconfigure(encoding='utf-8')
    os.environ.setdefault('PYTHONIOENCODING', 'utf-8')

import torch
import numpy as np

from config import SIMULATION_COUNT
from gpu_simulator import simulate_combination_gpu

TARGETS = []
for x in range(7):
    for y in range(6):
        TARGETS.append((x, y))

PERCENTILES = [10, 25, 50, 75, 90, 99]


def compute_stats(tensor_data):
    arr = tensor_data.numpy().astype(float)
    result = {'mean': np.mean(arr), 'std': np.std(arr)}
    for p in PERCENTILES:
        result[f'p{p}'] = np.percentile(arr, p)
    return result


def format_table(results, n_sims):
    print()
    print("=" * 100)
    print("  明日方舟：终末地 抽卡概率分布计算结果")
    print("=" * 100)
    print(f"  模拟次数: {n_sims:,}")
    print()

    # 角色池
    print("  【角色池付费抽数】")
    print(f"  {'目标':>4} | {'均值':>6} | {'P10':>5} | {'P25':>5} | {'P50':>5} | {'P75':>5} | {'P90':>5} | {'P99':>5}")
    print(f"  {'-'*4}-+-{'-'*6}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}")
    for (x, y), data in sorted(results.items()):
        cs = data['char_stats']
        label = f"{x}{y}"
        if target_char_copies(x) == 0:
            print(f"  {label:>4} | {'—':>6} | {'—':>5} | {'—':>5} | {'—':>5} | {'—':>5} | {'—':>5} | {'—':>5}")
        else:
            print(f"  {label:>4} | {cs['mean']:>6.0f} | {cs['p10']:>5.0f} | {cs['p25']:>5.0f} | "
                  f"{cs['p50']:>5.0f} | {cs['p75']:>5.0f} | {cs['p90']:>5.0f} | {cs['p99']:>5.0f}")
    print()

    # 武器池
    print("  【武器池付费申领数】(每次申领=10件武器)")
    print(f"  {'目标':>4} | {'均值':>6} | {'P10':>5} | {'P25':>5} | {'P50':>5} | {'P75':>5} | {'P90':>5} | {'P99':>5}")
    print(f"  {'-'*4}-+-{'-'*6}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}-+-{'-'*5}")
    for (x, y), data in sorted(results.items()):
        ws = data['weapon_stats']
        label = f"{x}{y}"
        if y == 0:
            print(f"  {label:>4} | {'—':>6} | {'—':>5} | {'—':>5} | {'—':>5} | {'—':>5} | {'—':>5} | {'—':>5}")
        else:
            print(f"  {label:>4} | {ws['mean']:>6.1f} | {ws['p10']:>5.0f} | {ws['p25']:>5.0f} | "
                  f"{ws['p50']:>5.0f} | {ws['p75']:>5.0f} | {ws['p90']:>5.0f} | {ws['p99']:>5.0f}")
    print()

    # 额外UP角色券
    print("  【武器池产出集成配额可兑换UP角色券】(最多5张)")
    has_weapon_targets = [(x, y) for (x, y) in sorted(results.keys()) if y > 0]
    if has_weapon_targets:
        print(f"  {'目标':>4} | {'平均券数':>8}")
        print(f"  {'-'*4}-+-{'-'*8}")
        for (x, y) in has_weapon_targets:
            bt = results[(x, y)]['bonus_stats']
            print(f"  {x}{y:>3} | {bt['mean']:>8.2f}")


def target_char_copies(x):
    return x + 1


def save_csv(results, filename="results.csv"):
    filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), filename)
    with open(filepath, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.writer(f)
        writer.writerow([
            '目标', '角色潜能', '武器精炼',
            '角色_均值', '角色_标准差',
            '角色_P10', '角色_P25', '角色_P50', '角色_P75', '角色_P90', '角色_P99',
            '武器_均值', '武器_标准差',
            '武器_P10', '武器_P25', '武器_P50', '武器_P75', '武器_P90', '武器_P99',
            '额外UP角色券_均值'
        ])
        for (x, y), data in sorted(results.items()):
            cs = data['char_stats']
            ws = data['weapon_stats']
            bt = data['bonus_stats']
            writer.writerow([
                f"{x}{y}", x, y,
                f"{cs['mean']:.1f}", f"{cs['std']:.1f}",
                f"{cs['p10']:.0f}", f"{cs['p25']:.0f}", f"{cs['p50']:.0f}",
                f"{cs['p75']:.0f}", f"{cs['p90']:.0f}", f"{cs['p99']:.0f}",
                f"{ws['mean']:.1f}", f"{ws['std']:.1f}",
                f"{ws['p10']:.0f}", f"{ws['p25']:.0f}", f"{ws['p50']:.0f}",
                f"{ws['p75']:.0f}", f"{ws['p90']:.0f}", f"{ws['p99']:.0f}",
                f"{bt['mean']:.2f}"
            ])
    print(f"\n  详细结果已保存至: {filepath}")


def main():
    n_sims = SIMULATION_COUNT
    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    gpu_name = torch.cuda.get_device_name(0) if device == 'cuda' else 'CPU'

    print(f"  明日方舟：终末地 抽卡概率计算器 (GPU加速)")
    print(f"  设备: {gpu_name}")
    print(f"  模拟次数: {n_sims:,} / 目标组合: {len(TARGETS)}个")
    print()

    start_time = time.time()
    results = {}
    total = len(TARGETS)

    for i, (x, y) in enumerate(TARGETS):
        tc = target_char_copies(x)
        tw = y

        t0 = time.time()
        paid_c, paid_w, bonus = simulate_combination_gpu(tc, tw, n_sims, device)
        dt = time.time() - t0

        results[(x, y)] = {
            'char_stats': compute_stats(paid_c),
            'weapon_stats': compute_stats(paid_w),
            'bonus_stats': compute_stats(bonus),
        }
        elapsed = time.time() - start_time
        print(f"\r  进度: {i+1}/{total} ({(i+1)/total*100:.0f}%) "
              f"| {x}{y} 用时{dt:.1f}s "
              f"| 总用时{elapsed:.0f}s", end='', flush=True)

    elapsed = time.time() - start_time
    print(f"\n\n  计算完成，总用时: {elapsed:.1f}s")

    format_table(results, n_sims)
    save_csv(results)


if __name__ == '__main__':
    main()
