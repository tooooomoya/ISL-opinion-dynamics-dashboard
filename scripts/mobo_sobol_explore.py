#!/usr/bin/env python3
"""Space-filling initial exploration (shared Sobol design) for GP-based multi-objective calibration.

19 searched dimensions on the widened (union) box; HK(shuffled) / Random / DC-SBM evaluated on the
same points. Raw fit, uniform initial opinions, 20,000 steps, 3 seeds per setting. Each job writes one
JSON (resumable: completed jobs are skipped). Job order is point-major, so stopping at any time leaves a
balanced prefix of the Sobol sequence. Targets are frozen from the 2026-10-29 raw-reduced study.

Per job we store the W-profile loss, root-attributed repost Q, and the within-bin Gini of
original+reshare and original-only counts (mean of the seven bin Ginis), the three BO objectives' inputs.
"""
import os
for key in ['OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS']:
    os.environ[key] = '1'
import argparse, concurrent.futures, hashlib, json, math, shutil, subprocess, sys, threading, time
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import qmc

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from calibration_metrics import gini, summarize  # noqa: E402

TARGETS = ROOT / 'results/calibration_raw_reduced_20261029/hkshuf/targets.json'
NETWORKS = ['hkshuf', 'random', 'dcsbm']
# (name, low, high, scale) ; scale in {lin, log, int, logint, sq}. 'sq' = low + (high-low)*u^2 (dense near low).
SPACE = [
    ('beta_h', 0, 12, 'lin'), ('like_max_dist', .1, 2, 'lin'), ('q_eta', .03, .3, 'log'),
    ('q_tau', .02, 2, 'log'), ('q_eps', 0, .3, 'sq'), ('q_init', 0, 20, 'lin'),
    ('rec_fraction', .05, .95, 'lin'), ('cost_post', 0, 2, 'lin'), ('cost_reshare', 0, 2, 'lin'),
    ('cost_rewire', 0, 4, 'lin'), ('recog_mix', 0, 1, 'lin'), ('recog_lambda', .25, 10, 'log'),
    ('dead_after', 10, 400, 'logint'), ('access_prob', .02, .3, 'log'), ('feed_capacity', 5, 40, 'int'),
    ('fy_beta', 0, 40, 'lin'), ('start_deg', 5, 50, 'int'), ('feed_u', 0, 1, 'lin'), ('feed_v', 0, 1, 'lin')]
NAMES = [s[0] for s in SPACE]
FIXED = dict(l_ref=1000, foryou_hop=5, foryou_hop_lambda=.5, rho_l=.3, rho_r=.3, trend_hop=5)
SOBOL_SEED = 20261030


def decode(u):
    p = {}
    for (name, lo, hi, sc), v in zip(SPACE, u):
        if sc == 'lin': x = lo + v * (hi - lo)
        elif sc == 'sq': x = lo + v * v * (hi - lo)
        elif sc in ('log', 'logint'): x = math.exp(math.log(lo) + v * (math.log(hi) - math.log(lo)))
        else: x = lo + v * (hi - lo)
        p[name] = int(min(hi, max(lo, round(x)))) if sc in ('int', 'logint') else float(x)
    return p


def design(n):
    return [decode(r) for r in qmc.Sobol(len(SPACE), scramble=True, seed=SOBOL_SEED).random_base2(int(math.log2(n)))]


def tokens(p, network, steps):
    q = dict(p); q.update(FIXED)
    rec = q.pop('rec_fraction'); u = q.pop('feed_u'); v = q.pop('feed_v')
    q.update(w_rec=10 * rec, w_fit=10 * (1 - rec), trend_share=math.sqrt(u) * (1 - v), foryou_share=math.sqrt(u) * v)
    q.update(hk_m=q['start_deg'], hk_a=4, hk_pt=.05, learner='bandit', rewire=True, rewire_gate=False,
             init_dist='uniform', fit_mode='raw', like_gate='noop', notify_original=1, trend_count='both',
             trend_tie='random', foryou_cand_max=300, metrics_heavy_every=100, metrics_every=100,
             calibration_log=True, log_gexf=False, log_repost_cascade=False, log_post_lifespan=False,
             n=1000, mu=0, network=network, steps=steps)
    if network == 'random': q['random_p'] = q['start_deg'] / 999
    elif network == 'dcsbm': q.update(sbm_deg=q['start_deg'], sbm_k=4, sbm_pin=.08, sbm_pout=.002, sbm_gamma=2.3)
    return q


def within_gini(folder, steps, n=1000):
    a = pd.read_csv(Path(folder) / 'metrics/calibration_activity.csv',
                    usecols=['start', 'step', 'agentId', 'intrinsicOpinion', 'nPost', 'nReshare'])
    if int(a.step.max()) != steps: raise ValueError('incomplete calibration window')
    a = a[a.start >= max(0, steps - 10000)]
    a = a.groupby('agentId').agg(op=('intrinsicOpinion', 'first'), post=('nPost', 'sum'), rs=('nReshare', 'sum'))
    if len(a) != n: raise ValueError('missing agents')
    bins = np.minimum(((a.op.to_numpy() + 1) * 3.5).astype(int), 6)
    out = {}
    for name, amt in [('all', (a.post + a.rs).to_numpy()), ('original', a.post.to_numpy())]:
        vals = [gini(amt[bins == b]) for b in range(7)]
        out[name + '_within_gini'] = float(np.mean(vals)); out[name + '_bin_ginis'] = vals
        out[name + '_zero_fraction'] = float((amt == 0).mean())
    out['repost_fraction'] = float(a.rs.sum() / max(1, a.rs.sum() + a.post.sum()))
    return out


class Explorer:
    def __init__(self, out, workers, steps, timeout):
        self.out, self.workers, self.steps, self.timeout = Path(out).resolve(), workers, steps, timeout
        for sub in ['jobs', 'logs', 'runs']: (self.out / sub).mkdir(parents=True, exist_ok=True)
        if not (self.out / 'classes').exists():
            shutil.copytree(ROOT / 'src', self.out / 'source')
            (self.out / 'classes').mkdir()
            cp = os.pathsep.join(map(str, ROOT.glob('lib/**/*.jar')))
            files = list(map(str, (self.out / 'source').rglob('*.java')))
            subprocess.run(['javac', '-cp', cp, '-d', str(self.out / 'classes'), *files], check=True)
            shutil.copy(TARGETS, self.out / 'targets.json')
            for f in ['mobo_sobol_explore.py', 'calibration_metrics.py']: shutil.copy(ROOT / 'scripts' / f, self.out / f)
        self.cp = os.pathsep.join(map(str, [self.out / 'classes', *ROOT.glob('lib/**/*.jar')]))
        self.target = json.loads((self.out / 'targets.json').read_text())
        self.lock = threading.Lock()

    def run(self, idx, p, network, seed):
        t = tokens(p, network, self.steps)
        key = hashlib.sha256(json.dumps([t, seed], sort_keys=True).encode()).hexdigest()[:16]
        saved = self.out / 'jobs' / f'{key}.json'
        if saved.exists() and json.loads(saved.read_text())['status'] == 'ok': return
        sub = self.out.relative_to(ROOT / 'results').as_posix() + '/runs/' + key
        t.update(seed=seed, results_subdir=sub, run_id=key, force=True)
        folder = ROOT / 'results' / sub / f'run_{seed}_id-{key}'
        log = self.out / 'logs' / f'{key}.log'
        res = dict(key=key, point_index=idx, network=network, seed=seed, params=p, steps=self.steps)
        t0 = time.time()
        for heap in (2, 4):
            cmd = ['java', f'-Xmx{heap}g', '-XX:+UseSerialGC', '-XX:ActiveProcessorCount=1', '-XX:+ExitOnOutOfMemoryError',
                   '-cp', self.cp, 'dynamics.OpinionDynamics',
                   *[f'{k}={str(v).lower() if isinstance(v, bool) else v}' for k, v in t.items()]]
            try:
                with log.open('w') as s: subprocess.run(cmd, cwd=ROOT, stdout=s, stderr=subprocess.STDOUT, timeout=self.timeout, check=True)
                text = log.read_text()
                if 'the sum of error reported : 0' not in text or 'AC Error:' in text: raise RuntimeError('invariant failure')
                res.update(summarize(folder, self.target, self.steps), **within_gini(folder, self.steps), status='ok')
                break
            except Exception as e:
                oom = 'OutOfMemory' in (log.read_text() if log.exists() else '')
                res.update(status='failed', error=f'{type(e).__name__}: {e}')
                if not (oom and heap == 2): break
        res['seconds'] = time.time() - t0
        saved.write_text(json.dumps(res))
        with self.lock:
            print(time.strftime('%H:%M:%S'), f'pt={idx} {network} s={seed} {res["status"]} {res["seconds"]:.0f}s',
                  f'W={res.get("all_activity_loss", float("nan")):.2f} Q={res.get("root", {}).get("q", float("nan")):.3f}',
                  f'G={res.get("all_within_gini", float("nan")):.3f}', flush=True)

    def main(self, points, seeds):
        jobs = [(i, p, net, s) for i, p in enumerate(points) for net in NETWORKS for s in seeds]
        with concurrent.futures.ThreadPoolExecutor(self.workers) as ex:
            list(ex.map(lambda a: self.run(*a), jobs))


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', default=str(ROOT / 'results/mobo_sobol_20261030'))
    ap.add_argument('--points', type=int, default=256, help='power of two')
    ap.add_argument('--seeds', type=int, default=3)
    ap.add_argument('--seed-offset', type=int, default=700000)
    ap.add_argument('--workers', type=int, default=28)
    ap.add_argument('--steps', type=int, default=20000)
    ap.add_argument('--timeout', type=int, default=3600)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    pts = design(a.points)
    if a.dry:
        print(json.dumps(pts[0], indent=1)); print(json.dumps(tokens(pts[0], 'dcsbm', a.steps), indent=1)); sys.exit()
    Explorer(a.output, a.workers, a.steps, a.timeout).main(pts, [a.seed_offset + i for i in range(a.seeds)])
