"""Matched Trend-to-For-You substitution, using frozen DC-SBM point-2 code and seeds."""
import os
for _key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[_key] = '1'

import argparse
import concurrent.futures
import fcntl
import hashlib
import json
import math
import shutil
import time
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from mobo_sobol_explore import Explorer, tokens, within_gini
from calibration_metrics import gini

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'results/low_cost_sbm_confirmation_20261106'
OUT = ROOT / 'results/dcsbm2_feed_substitution_20261112'
REPORT = ROOT / 'docs/report/dcsbm2-feed-substitution-2026-11-12'
SEEDS = list(range(740000, 740010))
STEPS = 20000
WORKERS = 10


def dump(path, value):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2) + '\n')
    temp.replace(path)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def job_key(params, seed):
    return hashlib.sha256(json.dumps([tokens(params, 'dcsbm', STEPS), seed], sort_keys=True).encode()).hexdigest()[:16]


def prepare():
    REPORT.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)
    reused = sorted([json.loads(p.read_text()) for p in (SOURCE / 'jobs').glob('*.json')], key=lambda j: j['seed'])
    assert len(reused) == 10 and {j['seed'] for j in reused} == set(SEEDS)
    base = reused[0]['params']
    assert all(j['status'] == 'ok' and j['valid'] and j['params'] == base and j['steps'] == STEPS and j['point_index'] == 2 for j in reused)
    assert base['feed_capacity'] == 35 and base['fy_beta'] == 0 and base['feed_v'] == 0
    total_algo = math.sqrt(base['feed_u'])
    conditions = [dict(id='baseline', label='0 FY / 33 Trend', fy_slots=0, trend_slots=33, beta=0., params=base, reused=True)]
    for slots in (16, 33):
        for beta in (0., 10.):
            p = dict(base, feed_v=((slots + .25) / 35) / total_algo, fy_beta=beta)
            conditions.append(dict(id=f'fy{slots}_beta{int(beta)}',
                                   label=f'{slots} FY / {33-slots} Trend · β={int(beta)}',
                                   fy_slots=slots, trend_slots=33-slots, beta=beta, params=p, reused=False))
    for c in conditions:
        t = tokens(c['params'], 'dcsbm', STEPS)
        f, tr = math.floor(t['foryou_share'] * 35), math.floor(t['trend_share'] * 35)
        assert (f, tr, 35-f-tr) == (c['fy_slots'], c['trend_slots'], 2)
        assert math.isclose(t['foryou_share'] + t['trend_share'], total_algo, abs_tol=1e-14)
        changed = {k for k in base if c['params'][k] != base[k]}
        assert changed <= {'feed_v', 'fy_beta'}
        c['tokens'] = t
    for j in reused:
        assert job_key(base, j['seed']) == j['key']
    for name in ('mobo_sobol_explore.py', 'calibration_metrics.py'):
        assert (ROOT / 'scripts' / name).read_bytes() == (SOURCE / name).read_bytes(), f'Changed measurement/runner: {name}'
    hashes = {str(p.relative_to(SOURCE)): digest(p) for sub in ('source', 'classes') for p in (SOURCE / sub).rglob('*') if p.is_file()}
    hashes.update({name: digest(SOURCE / name) for name in ('targets.json', 'calibration_metrics.py', 'mobo_sobol_explore.py')})
    design = dict(study='DC-SBM point 2 matched feed substitution', conditions=conditions,
                  steps=STEPS, calibration_window=[10000, 20000], descriptive_window=[15000, 20000],
                  seeds=SEEDS, workers=WORKERS, planned=50, new_runs=40, reused_runs=10,
                  baseline_source=str(SOURCE.relative_to(ROOT)), frozen_source_sha256=hashes,
                  interpretation='For You beta 0 controls stream mechanics; beta 10 adds opinion-based personalization. Chronological allocation stays two slots. Delivered feeds can underfill.',
                  primary_outcomes=['left and right extreme/neutral publication ratios separately',
                                    'both extremes above neutral per seed', 'initial/final same-sign follow edge fractions',
                                    'final-10k same-sign root repost event fraction',
                                    'last-observed recognition Gini and top-1% share across all agents',
                                    'final-5k received-like Gini and top-1% share across all agents'],
                  pairing='Identical seed, intrinsic opinions and initial graph checked against baseline; divergent random draw paths after intervention are expected.',
                  failures='Failed jobs reported explicitly; structurally invalid but successfully completed runs retained in intervention summaries.',
                  further_search_scheduled=False)
    if (OUT / 'design.json').exists():
        assert json.loads((OUT / 'design.json').read_text()) == design, 'Frozen design mismatch'
    dump(OUT / 'design.json', design)
    dump(REPORT / 'design.json', design)
    for sub in ('source', 'classes'):
        if not (OUT / sub).exists():
            shutil.copytree(SOURCE / sub, OUT / sub)
    for name in ('targets.json', 'calibration_metrics.py', 'mobo_sobol_explore.py'):
        if not (OUT / name).exists():
            shutil.copy(SOURCE / name, OUT / name)
    assert all(digest(OUT / name) == h for name, h in hashes.items())
    shutil.copy(Path(__file__), OUT / Path(__file__).name)
    return conditions, reused


def run_dir(source, job):
    return source / 'runs' / job['key'] / f"run_{job['seed']}_id-{job['key']}"


def top_share(values):
    a = np.asarray(values, dtype=float)
    return float(np.sort(a)[-max(1, math.ceil(len(a)*.01)):].sum()/a.sum()) if a.sum() else None


def measure(c, job, base_job):
    source = SOURCE if c['reused'] else OUT
    run = run_dir(source, job)
    base_run = run_dir(SOURCE, base_job)
    assert digest(run / 'degrees/edges_t0.csv') == digest(base_run / 'degrees/edges_t0.csv'), f'Initial graph mismatch {c["id"]} {job["seed"]}'
    initial = pd.read_csv(run / 'degrees/agent_snapshot_t0.csv').drop(columns='xhat')
    reference = pd.read_csv(base_run / 'degrees/agent_snapshot_t0.csv').drop(columns='xhat')
    # Platform estimates exist only when For You is enabled. Every agent/network field must match.
    pd.testing.assert_frame_equal(initial, reference, check_exact=True)
    s = pd.read_csv(run / 'degrees/agent_snapshot_final.csv').set_index('agentId')
    assert len(s) == 1000 and np.all(np.isfinite(s.recognition))
    x = s.intrinsicOpinion
    row = dict(condition=c['id'], label=c['label'], fy_slots=c['fy_slots'], trend_slots=c['trend_slots'],
               beta=c['beta'], seed=job['seed'], valid_for_calibration=job['valid'], run_dir=str(run.relative_to(ROOT)),
               root_Q=job['root']['q'], recognition_mean=float(s.recognition.mean()),
               recognition_gini=gini(s.recognition), recognition_top1=top_share(s.recognition),
               mean_within_bin_activity_gini=job['all_within_gini'], repost_fraction=job['repost_fraction'])
    for prefix, source_name in (('', 'all'), ('original_', 'original')):
        rates = np.asarray(job[f'{source_name}_rates'])
        ratio = rates/rates[3] if rates[3] > 0 else np.full(7, np.nan)
        for k in range(7):
            row[f'{prefix}ratio_{k}'] = float(ratio[k])
            row[f'{prefix}rate_{k}'] = float(rates[k])
        row[prefix+'both_extremes'] = bool(min(ratio[0], ratio[6]) > 1) if rates[3] > 0 else None
        row[prefix+'minimum_extreme_ratio'] = float(min(ratio[0], ratio[6]))
    row['both_inner_dips'] = bool(max(row['ratio_2'], row['ratio_4']) < 1) if np.isfinite(row['ratio_2']) else None
    for suffix in ('t0', 'final'):
        e = pd.read_csv(run / 'degrees' / f'edges_{suffix}.csv')
        same = (x.loc[e.follower].to_numpy() >= 0) == (x.loc[e.followee].to_numpy() >= 0)
        row['follow_same_sign_'+suffix] = float(same.mean())
    e = pd.concat([pd.read_csv(run / 'metrics' / f'calibration_root_{st}.csv') for st in (15000, 20000)])
    same = (x.loc[e.source].to_numpy() >= 0) == (x.loc[e.actor].to_numpy() >= 0)
    row['repost_same_sign'] = float(np.average(same, weights=e['count'])) if e['count'].sum() else None
    reactions = pd.read_csv(run / 'metrics/reactions_conv.csv')
    likes = reactions[reactions.type == 'like'].groupby('author')['count'].sum().reindex(s.index, fill_value=0)
    row.update(likes_received_gini=gini(likes), likes_received_top1=top_share(likes), likes_received_total=int(likes.sum()))
    a = pd.read_csv(run / 'metrics/agent_actions.csv')
    a = a[a.step > 15000].groupby('agentId')[['nPost', 'nLike', 'nReshare', 'nRewire']].sum().reindex(s.index, fill_value=0)
    counts = a.sum()
    for name, col in [('post', 'nPost'), ('like', 'nLike'), ('repost', 'nReshare'), ('rewire', 'nRewire')]:
        row['action_'+name] = float(counts[col]/counts.sum())
    for group, lo, hi in [('neutral', 0, 1/3), ('moderate', 1/3, 2/3), ('extreme', 2/3, 2)]:
        mask = (x.abs() >= lo) & (x.abs() < hi)
        row['recognition_'+group] = float(s.loc[mask, 'recognition'].mean())
        share = a.loc[mask].div(a.loc[mask].sum(axis=1), axis=0).mean()
        row['post_choice_'+group] = float(share.nPost)
        row['repost_choice_'+group] = float(share.nReshare)
    history = pd.read_csv(run / 'metrics/results.csv')
    h = history[history.step > 10000]
    for metric in ('meanIdentityFit', 'meanFeedSize', 'emptyFeedShare', 'meanRecognition'):
        row[metric+'_final10k'] = float(h[metric].mean())
    for stream in ('Trend', 'ForYou', 'Chrono'):
        # The stored means use population counts as denominator; summing them recovers delivered totals.
        delivered = sum((h[f'feed{stream}CountMean_{k}'] * h[f'popCountByClass_{k}']).sum() for k in range(5))
        row['delivered_'+stream] = float(delivered)
    delivered_total = sum(row['delivered_'+s] for s in ('Trend', 'ForYou', 'Chrono'))
    for stream in ('Trend', 'ForYou', 'Chrono'):
        row['delivered_'+stream+'_share'] = row['delivered_'+stream]/delivered_total if delivered_total else None
    if c['fy_slots'] == 0:
        assert row['delivered_ForYou'] == 0
    if c['trend_slots'] == 0:
        assert row['delivered_Trend'] == 0
    return row


def summarize(conditions, reused):
    rows, failed, pending = [], [], 0
    base_by_seed = {j['seed']: j for j in reused}
    for c in conditions:
        for seed in SEEDS:
            key = job_key(c['params'], seed)
            source = SOURCE if c['reused'] else OUT
            path = source / 'jobs' / f'{key}.json'
            if not path.exists():
                pending += 1
                continue
            try:
                job = json.loads(path.read_text())
            except json.JSONDecodeError:
                # A worker may still be writing its result; the final joined summary reads it again.
                pending += 1
                continue
            assert job['params'] == c['params'] and job['seed'] == seed
            if job['status'] != 'ok':
                failed.append(dict(condition=c['id'], seed=seed, error=job.get('error')))
                continue
            cached = OUT / 'measurements' / f'{key}.json'
            cached.parent.mkdir(exist_ok=True)
            if cached.exists():
                row = json.loads(cached.read_text())
            else:
                row = measure(c, job, base_by_seed[seed])
                dump(cached, row)
            rows.append(row)
    data = pd.DataFrame(rows)
    data.to_csv(REPORT / 'per_seed.csv', index=False)
    metrics = [c for c in data.select_dtypes(include=['number', 'bool']).columns if c not in ('seed', 'fy_slots', 'trend_slots', 'beta')]
    summaries = []
    for c in conditions:
        d = data[data.condition == c['id']]
        rec = dict(condition=c['id'], label=c['label'], fy_slots=c['fy_slots'], beta=c['beta'], n=len(d))
        for metric in metrics:
            rec[metric+'_mean'] = float(d[metric].mean()) if len(d) else None
            rec[metric+'_sd'] = float(d[metric].std(ddof=1)) if len(d) > 1 else None
        summaries.append(rec)
    summary = pd.DataFrame(summaries)
    summary.to_csv(REPORT / 'summary.csv', index=False)
    status = dict(status='running' if pending else ('complete' if not failed else 'completed_with_failures'),
                  planned=50, successful=len(data), reused=10, new_successful=len(data)-10,
                  pending=pending, failed=len(failed), calibration_valid=int(data.valid_for_calibration.sum()), updated=time.time())
    dump(REPORT / 'failures.json', failed)
    dump(REPORT / 'status.json', status)
    if not pending:
        dump(OUT / 'COMPLETE.json', status)
        contrasts(data, metrics)
        plot(data, conditions)
    return status


def contrasts(data, metrics):
    rows = []
    pairs = [(c, 'baseline') for c in data.condition.unique() if c != 'baseline']
    pairs += [('fy16_beta10', 'fy16_beta0'), ('fy33_beta10', 'fy33_beta0')]
    for treatment, control in pairs:
        t = data[data.condition == treatment].set_index('seed')
        b = data[data.condition == control].set_index('seed')
        common = t.index.intersection(b.index)
        for metric in metrics:
            delta = t.loc[common, metric].astype(float) - b.loc[common, metric].astype(float)
            delta = delta.dropna().to_numpy()
            if not len(delta):
                continue
            rng = np.random.default_rng(20261112)
            boot = rng.choice(delta, size=(20000, len(delta)), replace=True).mean(axis=1)
            rows.append(dict(treatment=treatment, control=control, metric=metric, pairs=len(delta),
                             paired_mean_change=float(delta.mean()), paired_sd=float(delta.std(ddof=1)) if len(delta)>1 else None,
                             bootstrap_low=float(np.quantile(boot, .025)), bootstrap_high=float(np.quantile(boot, .975))))
    pd.DataFrame(rows).to_csv(REPORT / 'paired_contrasts.csv', index=False)


def plot(data, conditions):
    colors = ['#555555', '#8db5d4', '#2166ac', '#d7a4bf', '#ae3377']
    fig, axes = plt.subplots(2, 3, figsize=(18, 10), layout='constrained')
    ax = axes[0, 0]
    for c, color in zip(conditions, colors):
        a = data[data.condition == c['id']][[f'ratio_{k}' for k in range(7)]].to_numpy()
        if len(a):
            ax.plot(range(7), a.mean(0), 'o-', color=color, label=c['label'])
    ax.axhline(1, color='.65', lw=.8)
    ax.set(xticks=range(7), xticklabels=['VL', 'L', 'SL', 'Neutral', 'SC', 'C', 'VC'],
           ylabel='Publication activity per person / neutral', title='Bilateral activity profiles · final 10k')
    ax.legend(fontsize=8)
    panels = [(axes[0, 1], ['ratio_0', 'ratio_6'], ['Left extreme', 'Right extreme'], 'Extreme activity relative to neutral'),
              (axes[0, 2], ['follow_same_sign_final', 'repost_same_sign'], ['Follow edges', 'Root repost events'], 'Ideological segregation'),
              (axes[1, 0], ['recognition_gini', 'likes_received_gini'], ['Recognition snapshot', 'Received likes, final 5k'], 'Concentration across all agents · Gini'),
              (axes[1, 1], ['recognition_top1', 'likes_received_top1'], ['Recognition snapshot', 'Received likes, final 5k'], 'Share held by the top 1% of agents'),
              (axes[1, 2], ['delivered_ForYou_share', 'delivered_Trend_share', 'delivered_Chrono_share'], ['For You', 'Trend', 'Chrono'], 'Delivered-content composition · sampled log steps')]
    for ax, metrics, labels, title in panels:
        for i, (metric, label) in enumerate(zip(metrics, labels)):
            values = [data[data.condition == c['id']][metric] for c in conditions]
            ax.errorbar(np.arange(5)+(i-(len(metrics)-1)/2)*.11,
                        [v.mean() for v in values], yerr=[v.std(ddof=1) for v in values],
                        marker='o', capsize=3, label=label)
        ax.set(xticks=range(5), xticklabels=['0 FY', '16 FY\nβ=0', '16 FY\nβ=10', '33 FY\nβ=0', '33 FY\nβ=10'], title=title)
        ax.legend(fontsize=8)
        if metrics[0] == 'ratio_0':
            ax.axhline(1, color='.65', lw=.8)
    for ax in axes.flat:
        ax.grid(alpha=.15)
    fig.suptitle('DC-SBM point 2 · matched replacement of Trend slots by For You\n'
                 '2 chronological slots fixed · 10 paired seeds · 20,000 steps · β=0 stream control / β=10 personalized ranking\n'
                 'Error bars: ±1 seed SD; recognition snapshot records each agent’s last observed reward level', fontsize=13)
    fig.savefig(REPORT / 'feed_substitution_results.png', dpi=180)
    plt.close(fig)


def run(conditions, reused):
    runner = Explorer(OUT, workers=WORKERS, steps=STEPS, timeout=7200)
    dump(OUT / 'RUNNING.json', dict(started=time.time(), pid=os.getpid()))
    print('START', summarize(conditions, reused), flush=True)
    tasks = [(c, seed) for seed in SEEDS for c in conditions if not c['reused']]
    tasks = [(c, seed) for c, seed in tasks
             if not (OUT / 'jobs' / f"{job_key(c['params'], seed)}.json").exists()
             or json.loads((OUT / 'jobs' / f"{job_key(c['params'], seed)}.json").read_text()).get('status') != 'ok']
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(runner.run, i, c['params'], 'dcsbm', seed) for i, (c, seed) in enumerate(tasks)]
        for f in concurrent.futures.as_completed(futures):
            f.result()
            print(summarize(conditions, reused), flush=True)
    print('FINISHED', summarize(conditions, reused), flush=True)
    (OUT / 'RUNNING.json').unlink(missing_ok=True)
    if (OUT / 'FAILED.json').exists():
        shutil.copy(OUT / 'FAILED.json', REPORT / 'resolved_reporting_error.json')
        (OUT / 'FAILED.json').unlink()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', action='store_true')
    parser.add_argument('--analyze', action='store_true')
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / 'manager.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            conditions, reused = prepare()
            if args.run:
                run(conditions, reused)
            elif args.analyze:
                print(summarize(conditions, reused))
            else:
                print('Validated:', [(c['id'], c['fy_slots'], c['trend_slots'], c['beta']) for c in conditions])
        except Exception as error:
            dump(OUT / 'FAILED.json', dict(error=f'{type(error).__name__}: {error}', updated=time.time()))
            raise
