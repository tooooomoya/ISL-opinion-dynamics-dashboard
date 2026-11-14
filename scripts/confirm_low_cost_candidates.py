"""Confirm all 18 lower-cost candidates on ten fresh seeds; reuse SBM point 2."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import argparse
import concurrent.futures
import fcntl
import hashlib
import json
import shutil
import time
from pathlib import Path
import numpy as np
import pandas as pd
from mobo_sobol_explore import Explorer

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/mobo_low_cost_20261102'
REUSE=ROOT/'results/low_cost_sbm_confirmation_20261106'
OUTPUT=ROOT/'results/low_cost_all_confirmation_20261110'
REPORT=ROOT/'docs/report/low-cost-all-confirmation-2026-11-10'
SEEDS=list(range(740000,740010))
WORKERS=10


def dump(path,data):
    temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(json.dumps(data,indent=2)+'\n');temp.replace(path)


def load_jobs(directory):
    records=[]
    for f in (directory/'jobs').glob('*.json'):
        try:
            records.append(json.loads(f.read_text()))
        except json.JSONDecodeError:
            # Explorer writes jobs directly; another worker may still be writing.
            # The final summary, after joining all workers, must read every job.
            if directory!=OUTPUT:
                raise
    return records


def prepare():
    OUTPUT.mkdir(parents=True,exist_ok=True);REPORT.mkdir(parents=True,exist_ok=True)
    search=load_jobs(SOURCE);candidates=[]
    assert len(search)==54 and not set(SEEDS)&{j['seed'] for j in search}
    for net in ('hkshuf','random','dcsbm'):
        for index in range(6):
            js=[j for j in search if j['network']==net and j['point_index']==index]
            assert len(js)==3 and all(j['status']=='ok' and j['valid'] and j['steps']==20000 for j in js)
            p=js[0]['params'];assert all(j['params']==p for j in js)
            candidates.append(dict(network=net,point_index=index,params=p))
    reused=load_jobs(REUSE)
    sbm=next(c for c in candidates if c['network']=='dcsbm' and c['point_index']==2)
    assert len(reused)==10 and {j['seed'] for j in reused}==set(SEEDS)
    assert all(j['status']=='ok' and j['valid'] and j['params']==sbm['params'] and j['steps']==20000 and j['network']=='dcsbm' and j['point_index']==2 for j in reused)
    for name in ('calibration_metrics.py','mobo_sobol_explore.py'):
        assert (ROOT/'scripts'/name).read_bytes()==(SOURCE/name).read_bytes(),f'Changed pipeline: {name}'
    assert (SOURCE/'targets.json').read_bytes()==(REUSE/'targets.json').read_bytes()
    for name in ('classes','source'):
        if not (OUTPUT/name).exists():shutil.copytree(SOURCE/name,OUTPUT/name)
    for name in ('targets.json','calibration_metrics.py','mobo_sobol_explore.py'):
        if not (OUTPUT/name).exists():shutil.copy(SOURCE/name,OUTPUT/name)
    design=dict(candidates=candidates,seeds=SEEDS,total_conditions=18,total_evaluations=180,new_evaluations=170,reused_evaluations=10,
        reuse=str(REUSE.relative_to(ROOT)),workers=WORKERS,steps=20000,measurement_window_steps=10000,
        init_dist='uniform',fit_mode='raw',further_search_scheduled=False,
        scope='All six candidates per network from the bounded lower-cost BO round; separate network conditions',
        paired_seeds='Same ten seeds across candidates; independent of the three search seeds',
        objectives=['symmetric full-W activity ratios','mean within-bin activity Gini','root repost Q'],
        diagnostics=['fraction of seeds with W inner troughs','repost publication fraction','action composition','degree and network structure'],
        code_sha256={n:hashlib.sha256((SOURCE/n).read_bytes()).hexdigest() for n in ('calibration_metrics.py','mobo_sobol_explore.py')})
    if (OUTPUT/'design.json').exists():assert json.loads((OUTPUT/'design.json').read_text())==design
    dump(OUTPUT/'design.json',design);dump(REPORT/'design.json',design)
    shutil.copy(Path(__file__),OUTPUT/Path(__file__).name)
    return candidates


def summarize():
    jobs=load_jobs(OUTPUT)+load_jobs(REUSE)
    assert len({(j['network'],j['point_index'],j['seed']) for j in jobs})==len(jobs)
    rows=[]
    for j in jobs:
        if j['status']!='ok':continue
        ratios=j['all_neutral_ratios_smoothed']
        rows.append(dict(network=j['network'],point_index=j['point_index'],seed=j['seed'],valid=j['valid'],W=j['all_activity_loss'],G=j['all_within_gini'],Q=j['root']['q'],repost_fraction=j['repost_fraction'],inner_trough=ratios[2]<1,full_W=ratios[0]>ratios[1]>ratios[2] and ratios[2]<1,**{f'ratio_{k}':v for k,v in enumerate(ratios)}))
    data=pd.DataFrame(rows).sort_values(['network','point_index','seed'])
    data.to_csv(REPORT/'per_seed.csv',index=False)
    summaries=[]
    for (net,index),d in data.groupby(['network','point_index']):
        r=dict(network=net,point_index=int(index),successful=len(d),valid_seeds=int(d.valid.sum()),inner_trough_seeds=int(d.inner_trough.sum()),full_W_seeds=int(d.full_W.sum()))
        for metric in ('W','G','Q','repost_fraction','ratio_0','ratio_1','ratio_2','ratio_3'):
            r[metric+'_mean']=float(d[metric].mean());r[metric+'_sd']=float(d[metric].std(ddof=1)) if len(d)>1 else None
        summaries.append(r)
    pd.DataFrame(summaries).to_csv(REPORT/'confirmation_summary.csv',index=False)
    status=dict(status='running',planned=180,new_planned=170,reused=10,successful=len(data),failed=sum(j['status']!='ok' for j in jobs),valid_runs=sum(j.get('valid',False) for j in jobs),updated=time.time())
    if len(jobs)==180:status['status']='complete' if len(data)==180 and status['valid_runs']==180 else 'completed_with_issues'
    dump(REPORT/'status.json',status)
    if len(jobs)==180:dump(OUTPUT/'COMPLETE.json',status)
    return status


def run():
    candidates=prepare();runner=Explorer(OUTPUT,workers=WORKERS,steps=20000,timeout=3600)
    dump(OUTPUT/'RUNNING.json',dict(started=time.time(),pid=os.getpid(),new_jobs=170,workers=WORKERS))
    tasks=[(c,seed) for seed in SEEDS for c in candidates if not (c['network']=='dcsbm' and c['point_index']==2)]
    assert len(tasks)==170
    print('START all 18 lower-cost candidates; 10 fresh seeds each; 170 new jobs, 10 reused',flush=True)
    summarize()
    with concurrent.futures.ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures=[pool.submit(runner.run,c['point_index'],c['params'],c['network'],seed) for c,seed in tasks]
        for f in concurrent.futures.as_completed(futures):
            f.result();print(summarize(),flush=True)
    print('FINISHED',summarize(),flush=True);(OUTPUT/'RUNNING.json').unlink(missing_ok=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',action='store_true');args=ap.parse_args()
    OUTPUT.mkdir(parents=True,exist_ok=True)
    with (OUTPUT/'manager.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.run:
            try:run()
            except Exception as e:
                dump(OUTPUT/'FAILED.json',dict(error=f'{type(e).__name__}: {e}'));raise
        else:print('Validated candidates:',len(prepare()))
