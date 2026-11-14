"""Render bilateral activity profiles from the selected ten-seed confirmation runs."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'results/low_cost_all_confirmation_20261110'
OUT = ROOT / 'docs/report/low-cost-selected-confirmation-2026-11-12'
CONDITIONS = [('dcsbm', 2, 'DC-SBM', '#7b62a3'),
              ('hkshuf', 4, 'HK-shuffled', '#427ea8')]
BINS = ['VL', 'L', 'SL', 'Neutral', 'SC', 'C', 'VC']


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    reuse = ROOT / json.loads((SOURCE / 'design.json').read_text())['reuse']
    target = json.loads((SOURCE / 'targets.json').read_text())
    target_ratios = np.asarray(target['symmetric_neutral']['ratios'])[[0, 1, 2, 3, 2, 1, 0]]
    groups = {}
    rows = []
    for network, point, label, color in CONDITIONS:
        source = reuse if network == 'dcsbm' else SOURCE
        jobs = sorted([json.loads(p.read_text()) for p in (source / 'jobs').glob('*.json')], key=lambda j: j['seed'])
        jobs = [j for j in jobs if j['network'] == network and j['point_index'] == point]
        assert len(jobs) == 10 and {j['seed'] for j in jobs} == set(range(740000, 740010))
        assert all(j['status'] == 'ok' and j['valid'] and j['steps'] == 20000 and j['params'] == jobs[0]['params'] for j in jobs)
        ratios = []
        for job in jobs:
            rates = np.asarray(job['all_rates'])
            assert rates.shape == (7,) and rates[3] > 0
            ratio = rates / rates[3]
            ratios.append(ratio)
            rows.append(dict(network=network, point_index=point, seed=job['seed'],
                             **dict(zip(BINS, ratio)),
                             both_ends=bool(min(ratio[0], ratio[6]) > 1),
                             both_inner_dips=bool(max(ratio[2], ratio[4]) < 1),
                             G=job['all_within_gini'], Q=job['root']['q'],
                             repost_fraction=job['repost_fraction']))
        groups[network] = np.asarray(ratios)
    data = pd.DataFrame(rows)
    data.to_csv(OUT / 'bilateral_activity_per_seed.csv', index=False)

    def panel(ax, condition):
        network, point, label, color = condition
        ratios = groups[network]
        d = data[data.network == network]
        for i, ratio in enumerate(ratios):
            ax.plot(range(7), ratio, color=color, alpha=.18, lw=1,
                    label='Individual confirmation seeds' if i == 0 else None)
        ax.plot(range(7), target_ratios, 'o--', color='black', lw=1.5, ms=4,
                label='Symmetric empirical target')
        ax.errorbar(range(7), ratios.mean(0), yerr=ratios.std(0, ddof=1),
                    color=color, marker='o', lw=2, capsize=4,
                    label='Model mean ± seed SD')
        ax.axhline(1, color='.6', lw=.8)
        for x in (0, 6):
            ax.annotate(f'{ratios[:, x].mean():.2f}×', (x, ratios[:, x].mean()),
                        xytext=(0, 14), textcoords='offset points', ha='center',
                        color=color, weight='bold', fontsize=11)
        ax.set(xticks=range(7), xticklabels=BINS, ylim=(.45, 2.5),
               ylabel='Original + repost activity per person / neutral',
               title=f'{label} · point {point}\nBoth ends > neutral: {d.both_ends.sum()}/10 seeds; both inner dips: {d.both_inner_dips.sum()}/10')
        ax.grid(alpha=.15)
        ax.legend(fontsize=8, loc='upper center')
        ax.text(.5, -.16,
                f'Within-bin Gini {d.G.mean():.3f} ± {d.G.std():.3f}   |   Root repost Q {d.Q.mean():.3f} ± {d.Q.std():.3f}\n'
                f'Reposts / publications: {100*d.repost_fraction.mean():.1f}%   |   Neutral-adjacent means: '
                f'{ratios[:,2].mean():.3f}, {ratios[:,4].mean():.3f}',
                transform=ax.transAxes, ha='center', va='top', fontsize=9)

    title = ('Selected lower-cost confirmation · 10 fresh seeds per condition · 20,000 steps\n'
             'Final 10,000 steps · model sides shown separately; no mirror averaging')
    footer = ('Neutral = 1 in each seed. Both ends: VL > 1 and VC > 1. Inner dips: SL < 1 and SC < 1.\n'
              'Raw per-person rates; target is symmetrized. Error bars show seed SD, not confidence intervals.')
    fig, axes = plt.subplots(1, 2, figsize=(15, 6.8))
    fig.subplots_adjust(left=.065, right=.985, top=.80, bottom=.27, wspace=.22)
    for ax, condition in zip(axes, CONDITIONS):
        panel(ax, condition)
    fig.suptitle(title, fontsize=14, y=.97)
    fig.text(.5, .025, footer, ha='center', fontsize=9)
    fig.savefig(OUT / 'selected_confirmation_activity.png', dpi=180)
    plt.close(fig)
    for condition in CONDITIONS:
        network, point, _, _ = condition
        fig, ax = plt.subplots(figsize=(9, 7))
        fig.subplots_adjust(left=.10, right=.97, top=.80, bottom=.27)
        panel(ax, condition)
        fig.suptitle(title, fontsize=12, y=.97)
        fig.text(.5, .025, footer, ha='center', fontsize=8)
        fig.savefig(OUT / f'{network}_point_{point}_activity.png', dpi=180)
        plt.close(fig)
    print('Saved bilateral activity PNGs:', OUT)


if __name__ == '__main__':
    main()
