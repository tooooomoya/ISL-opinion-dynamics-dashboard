"""Matched one-parameter temperature sweep on four confirmed extreme-vocal settings."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import argparse
import concurrent.futures
import fcntl
import hashlib
import json
import shutil
import time
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from mobo_sobol_explore import Explorer, tokens

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/tau_sweep_20261114'
REPORT = ROOT / 'docs/report/tau-sweep-2026-11-14'
SOURCE = ROOT / 'results/low_cost_all_confirmation_20261110'
SBM = ROOT / 'results/low_cost_sbm_confirmation_20261106'
SEEDS = list(range(740000, 740005))
LEVELS = [.02, .04, .08, .16, .32, .64, 1.28, 2.]
STEPS = 20000


def dump(path, value):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')
    temp.replace(path)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def key_for(params, network, seed):
    return hashlib.sha256(json.dumps([tokens(params, network, STEPS), seed], sort_keys=True).encode()).hexdigest()[:16]


def prepare():
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    original = json.loads((SOURCE / 'design.json').read_text())
    frozen = {str(p.relative_to(SOURCE)): sha(p) for sub in ('source', 'classes')
              for p in (SOURCE / sub).rglob('*') if p.is_file()}
    frozen.update({n: sha(SOURCE / n) for n in ('targets.json', 'mobo_sobol_explore.py', 'calibration_metrics.py')})
    for name in ('mobo_sobol_explore.py', 'calibration_metrics.py'):
        assert sha(ROOT / 'scripts' / name) == frozen[name], f'Runner changed: {name}'
    assert all(sha(SBM / name) == digest for name, digest in frozen.items()), 'Baseline code mismatch'
    jobs = {}
    for source in (SOURCE, SBM):
        for p in (source / 'jobs').glob('*.json'):
            j = json.loads(p.read_text())
            jobs[j['key']] = (source, j)
    settings, conditions = [], []
    for net, index, label in [('dcsbm', 2, 'DC-SBM 2 · recognition dominated'),
                              ('hkshuf', 1, 'HK-shuffled 1 · identity-fit dominated'),
                              ('hkshuf', 4, 'HK-shuffled 4 · mixed reward'),
                              ('random', 2, 'Random 2 · recognition dominated')]:
        base = next(c['params'] for c in original['candidates'] if c['network'] == net and c['point_index'] == index)
        setting = dict(id=f'{net}_{index}', network=net, point_index=index, label=label,
                       baseline_tau=base['q_tau'], params=base, baselines={})
        for seed in SEEDS:
            key = key_for(base, net, seed)
            source, j = jobs[key]
            assert j['status'] == 'ok' and j['params'] == base and j['steps'] == STEPS
            setting['baselines'][str(seed)] = dict(source=str(source.relative_to(ROOT)), key=key)
        settings.append(setting)
        for tau in sorted(set(LEVELS + [base['q_tau']])):
            p = dict(base, q_tau=tau)
            assert {k for k in base if p[k] != base[k]} <= {'q_tau'}
            before, after = tokens(base, net, STEPS), tokens(p, net, STEPS)
            assert {k for k in before if before[k] != after[k]} <= {'q_tau'}
            conditions.append(dict(setting=setting['id'], network=net, point_index=index,
                                   tau=tau, params=p, baseline=tau == base['q_tau']))
    design = dict(study='Matched q_tau intervention', settings=settings, conditions=conditions,
                  seeds=SEEDS, tau_grid=LEVELS, steps=STEPS, measurement_window=[10000, 20000],
                  planned=len(conditions)*len(SEEDS), reused=20, new_runs=len(conditions)*len(SEEDS)-20,
                  frozen_sha256=frozen, runner_sha256=sha(Path(__file__)),
                  pairing='Same five seeds at every temperature; exact initial agent/edge matching verified.',
                  selection='Four previously ten-seed-confirmed extreme-vocal settings; deliberately varied regimes, not a representative sample.',
                  interpretation='Within-setting effects of changing tau; tau also affects learning trajectories. No necessity/sufficiency claim across all settings.',
                  failures='Report failures; retain successful runs regardless of old calibration validity.')
    if (OUT / 'design.json').exists():
        assert json.loads((OUT / 'design.json').read_text()) == design, 'Frozen design mismatch'
    dump(OUT / 'design.json', design)
    dump(REPORT / 'design.json', design)
    for sub in ('source', 'classes'):
        if not (OUT / sub).exists():
            shutil.copytree(SOURCE / sub, OUT / sub)
    for name in ('targets.json', 'mobo_sobol_explore.py', 'calibration_metrics.py'):
        if not (OUT / name).exists():
            shutil.copy(SOURCE / name, OUT / name)
    assert all(sha(OUT / name) == digest for name, digest in frozen.items())
    shutil.copy(Path(__file__), OUT / Path(__file__).name)
    return design


def run_dir(source, key, seed):
    return source / 'runs' / key / f'run_{seed}_id-{key}'


def measure(c, seed, j, source, setting):
    run = run_dir(source, j['key'], seed)
    ref = setting['baselines'][str(seed)]
    baseline = run_dir(ROOT / ref['source'], ref['key'], seed)
    assert sha(run / 'degrees/edges_t0.csv') == sha(baseline / 'degrees/edges_t0.csv'), 'Initial graph mismatch'
    pd.testing.assert_frame_equal(pd.read_csv(run / 'degrees/agent_snapshot_t0.csv'),
                                  pd.read_csv(baseline / 'degrees/agent_snapshot_t0.csv'), check_exact=True)
    row = dict(setting=c['setting'], tau=c['tau'], seed=seed, baseline=c['baseline'],
               valid_for_calibration=bool(j['valid']), root_Q=j['root']['q'],
               within_bin_gini=j['all_within_gini'], repost_fraction=j['repost_fraction'],
               run_dir=str(run.relative_to(ROOT)))
    for kind, prefix in [('all', ''), ('original', 'original_')]:
        rates = np.asarray(j[kind + '_rates'])
        assert np.isfinite(rates).all() and (rates >= 0).all()
        # Undefined ratios remain missing; do not smooth silent neutral bins.
        for k in range(7):
            row[f'{prefix}rate_{k}'] = float(rates[k])
            row[f'{prefix}ratio_{k}'] = float(rates[k]/rates[3]) if rates[3] else None
    row['both_extremes'] = bool(row['ratio_0'] > 1 and row['ratio_6'] > 1) if row['rate_3'] else None
    row['both_extremes_20pct'] = bool(row['ratio_0'] >= 1.2 and row['ratio_6'] >= 1.2) if row['rate_3'] else None
    return row


def summarize(design):
    rows, failures, pending = [], [], 0
    settings = {s['id']: s for s in design['settings']}
    for c in design['conditions']:
        s = settings[c['setting']]
        for seed in SEEDS:
            key = key_for(c['params'], c['network'], seed)
            source = ROOT / s['baselines'][str(seed)]['source'] if c['baseline'] else OUT
            path = source / 'jobs' / f'{key}.json'
            if not path.exists():
                pending += 1
                continue
            try:
                j = json.loads(path.read_text())
            except json.JSONDecodeError:
                pending += 1
                continue
            assert j['params'] == c['params'] and j['seed'] == seed and j['steps'] == STEPS
            if j['status'] != 'ok':
                failures.append(dict(setting=c['setting'], tau=c['tau'], seed=seed, error=j.get('error')))
                continue
            cache = OUT / 'measurements' / f'{key}.json'
            cache.parent.mkdir(exist_ok=True)
            if not cache.exists():
                dump(cache, measure(c, seed, j, source, s))
            rows.append(json.loads(cache.read_text()))
    data = pd.DataFrame(rows)
    assert not data.duplicated(['setting', 'tau', 'seed']).any()
    data.to_csv(REPORT / 'per_seed.csv', index=False)
    metrics = ['ratio_0', 'ratio_6', 'rate_0', 'rate_3', 'rate_6', 'original_ratio_0',
               'original_ratio_6', 'repost_fraction', 'within_bin_gini', 'root_Q']
    summary, contrasts = [], []
    for c in design['conditions']:
        d = data[(data.setting == c['setting']) & (data.tau == c['tau'])]
        r = dict(setting=c['setting'], tau=c['tau'], baseline=c['baseline'], n=len(d),
                 bilateral_seeds=int(d.both_extremes.fillna(False).sum()),
                 bilateral_20pct_seeds=int(d.both_extremes_20pct.fillna(False).sum()))
        for metric in metrics:
            r[metric+'_mean'] = d[metric].mean()
            r[metric+'_sd'] = d[metric].std(ddof=1)
        summary.append(r)
        if not c['baseline'] and len(d):
            b = data[(data.setting == c['setting']) & data.baseline]
            paired = d.merge(b, on='seed', suffixes=('_t', '_b'), validate='one_to_one')
            for metric in metrics:
                diff = (paired[metric+'_t']-paired[metric+'_b']).dropna().to_numpy()
                if not len(diff):
                    continue
                boot = np.random.default_rng(20261114).choice(diff, (10000, len(diff)), replace=True).mean(axis=1)
                contrasts.append(dict(setting=c['setting'], tau=c['tau'], metric=metric, pairs=len(diff),
                                      mean_change=diff.mean(), low=np.quantile(boot, .025), high=np.quantile(boot, .975)))
    summary = pd.DataFrame(summary)
    summary.to_csv(REPORT / 'summary.csv', index=False)
    pd.DataFrame(contrasts).to_csv(REPORT / 'paired_contrasts.csv', index=False)
    status = dict(status='running' if pending else ('complete' if not failures else 'completed_with_failures'),
                  planned=design['planned'], successful=len(data), reused=20, new_successful=len(data)-20,
                  pending=pending, failed=len(failures), updated=time.time())
    dump(REPORT / 'status.json', status)
    dump(REPORT / 'failures.json', failures)
    write_report(design, summary, status)
    if not pending:
        plot(design, data, summary)
        dump(OUT / 'COMPLETE.json', status)
    return status


def write_report(design, summary, status):
    lines = ['# Tau sweep results', '',
             f"Status: **{status['status']}**; {status['successful']}/{status['planned']} successful, "
             f"{status['pending']} pending, {status['failed']} failed. Includes 20 reused baseline runs.", '',
             'Five paired seeds per condition, 20,000 steps; final-10k per-person original-plus-repost rates. '
             'Left/right ratios are calculated within seed before averaging. '
             'All other parameters and the simulator snapshot are fixed within each setting. '
             'Successful outcomes are retained regardless of the prior calibration realism screen.', '',
             'Incomplete cells are omitted below. Seed SD in summary.csv measures variability; paired_contrasts.csv '
             'contains treatment-minus-original-tau changes and descriptive 95% paired bootstrap intervals '
             '(10,000 resamples, five pairs; no multiplicity adjustment). '
             'The selected settings support local intervention claims, not universal necessity or sufficiency. '
             'The five seeds reuse a prespecified subset of existing confirmations; they are independent of the original search, '
             'but are not a fresh validation of setting selection.', '',
             '| Setting | Tau | Original tau? | Left / neutral | Right / neutral | Both > neutral | Left / neutral / right absolute rate* |',
             '|---|---:|---|---:|---:|---:|---|']
    for r in summary.itertuples():
        if r.n != len(SEEDS):
            continue
        lines.append(f'| {r.setting} | {r.tau:.6g} | {"yes" if r.baseline else ""} | '
                     f'{r.ratio_0_mean:.3f} | {r.ratio_6_mean:.3f} | {r.bilateral_seeds}/5 | '
                     f'{1000*r.rate_0_mean:.2f} / {1000*r.rate_3_mean:.2f} / {1000*r.rate_6_mean:.2f} |')
    lines += ['', '*Publications per person per 1,000 simulation steps. '
              'Absolute rates distinguish changes in extreme activity from faster neutral growth.', '',
              'See README.md and design.json for the prospective design, provenance, and resumption command.']
    (REPORT / 'results.md').write_text('\n'.join(lines)+'\n')


def plot(design, data, summary):
    fig, axes = plt.subplots(2, 4, figsize=(17, 8), layout='constrained')
    for col, setting in enumerate(design['settings']):
        d = summary[(summary.setting == setting['id']) & (summary.n == len(SEEDS))].sort_values('tau')
        for metric, label, color in [('ratio_0', 'Left / neutral', '#4679a5'), ('ratio_6', 'Right / neutral', '#b65550')]:
            axes[0, col].errorbar(d.tau, d[metric+'_mean'], yerr=d[metric+'_sd'], marker='o', label=label, color=color, capsize=2)
        for k, label, color in [(0, 'Left extreme', '#4679a5'), (3, 'Neutral', '#666666'), (6, 'Right extreme', '#b65550')]:
            axes[1, col].plot(d.tau, 1000*d[f'rate_{k}_mean'], 'o-', label=label, color=color)
        for row in range(2):
            ax = axes[row, col]
            ax.set_xscale('log')
            ax.axvline(setting['baseline_tau'], ls=':', color='.5')
            ax.grid(alpha=.2)
            ax.set_xlabel('q_tau')
        axes[0, col].axhline(1, ls='--', color='.5')
        axes[0, col].set_title(setting['label'], fontsize=10)
    axes[0, 0].set_ylabel('Extreme / neutral activity (mean ± seed SD)')
    axes[1, 0].set_ylabel('Publications per person per 1,000 steps')
    axes[0, 0].legend(fontsize=8)
    axes[1, 0].legend(fontsize=8)
    fig.suptitle('Matched temperature interventions · five paired seeds · 20k steps\nDotted line: original tau; activity measured over final 10k')
    fig.savefig(REPORT / 'tau_response.png', dpi=180)
    plt.close(fig)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--analyze', action='store_true')
    ap.add_argument('--workers', type=int, default=16)
    args = ap.parse_args()
    if not 1 <= args.workers <= 16:
        ap.error('workers must be between 1 and 16 (resource budget)')
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'manager.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        design = prepare()
        print(summarize(design), flush=True)
        if not args.run:
            return
        dump(OUT / 'RUNNING.json', dict(pid=os.getpid(), workers=args.workers, started=time.time()))
        runner = Explorer(OUT, workers=args.workers, steps=STEPS, timeout=3600)
        # Balanced seed-major order leaves interpretable partial curves if interrupted.
        tasks = [(c, seed) for seed in SEEDS for c in design['conditions'] if not c['baseline']]
        try:
            with concurrent.futures.ThreadPoolExecutor(args.workers) as pool:
                futures = [pool.submit(runner.run, c['point_index'], c['params'], c['network'], seed) for c, seed in tasks]
                for future in concurrent.futures.as_completed(futures):
                    future.result()
                    print(summarize(design), flush=True)
            print('FINISHED', summarize(design), flush=True)
            (OUT / 'RUNNING.json').unlink(missing_ok=True)
            (OUT / 'FAILED.json').unlink(missing_ok=True)
        except Exception as e:
            dump(OUT / 'FAILED.json', dict(error=f'{type(e).__name__}: {e}', updated=time.time()))
            raise


if __name__ == '__main__':
    main()
