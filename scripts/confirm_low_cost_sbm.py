"""Independent ten-seed confirmation of lower-cost DC-SBM point 2 only."""
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import argparse
import concurrent.futures
import fcntl
import hashlib
import json
import math
import shutil
import time
from pathlib import Path
import numpy as np
import pandas as pd
from mobo_sobol_explore import Explorer

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/mobo_low_cost_20261102'
OUTPUT=ROOT/'results/low_cost_sbm_confirmation_20261106'
REPORT=ROOT/'docs/report/low-cost-sbm-confirmation-2026-11-06'
SEEDS=list(range(740000,740010))


def dump(path,data):
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(data,indent=2)+'\n')
    temporary.replace(path)


def prepare():
    OUTPUT.mkdir(parents=True,exist_ok=True);REPORT.mkdir(parents=True,exist_ok=True)
    selected=[json.loads(f.read_text()) for f in (SOURCE/'jobs').glob('*.json')]
    selected=sorted([j for j in selected if j['network']=='dcsbm' and j['point_index']==2],key=lambda j:j['seed'])
    assert len(selected)==3 and all(j['status']=='ok' and j['valid'] for j in selected)
    params=selected[0]['params']
    assert all(j['params']==params and j['steps']==20000 for j in selected)
    # Fresh relative to every saved job in the source, not just the selected condition.
    all_source=[json.loads(f.read_text()) for f in (SOURCE/'jobs').glob('*.json')]
    assert not set(SEEDS)&{j['seed'] for j in all_source}
    for study in ROOT.glob('results/*'):
        if study!=OUTPUT and (study/'design.json').exists():
            design=json.loads((study/'design.json').read_text())
            assert not set(SEEDS)&set(design.get('seeds',[])), f'Seeds already used: {study}'
    for name in ('calibration_metrics.py','mobo_sobol_explore.py'):
        assert (ROOT/'scripts'/name).read_bytes()==(SOURCE/name).read_bytes(), f'Code changed: {name}'
    for name in ('classes','source'):
        if not (OUTPUT/name).exists():shutil.copytree(SOURCE/name,OUTPUT/name)
    for name in ('targets.json','calibration_metrics.py','mobo_sobol_explore.py'):
        if not (OUTPUT/name).exists():shutil.copy(SOURCE/name,OUTPUT/name)
    design=dict(network='dcsbm',source=str(SOURCE.relative_to(ROOT)),source_point_index=2,
        params=params,selection_seed_ids=[j['seed'] for j in selected],seeds=SEEDS,
        jobs=10,workers=10,steps=20000,measurement_window_steps=10000,
        init_dist='uniform',fit_mode='raw',selection='User chose promising W/Q tradeoff; not a scalar optimum',
        objectives=['symmetric full-W activity ratios','mean within-bin activity Gini','root repost Q'],
        diagnostic_only=['repost fraction','rewiring share','network snapshots','degree distribution'],
        further_search_scheduled=False,code_sha256={name:hashlib.sha256((SOURCE/name).read_bytes()).hexdigest() for name in ('calibration_metrics.py','mobo_sobol_explore.py')})
    if (OUTPUT/'design.json').exists():assert json.loads((OUTPUT/'design.json').read_text())==design
    dump(OUTPUT/'design.json',design);dump(REPORT/'design.json',design)
    pd.DataFrame([params]).to_csv(REPORT/'parameters.csv',index=False)
    shutil.copy(Path(__file__),OUTPUT/Path(__file__).name)
    return params


def summarize():
    records=[json.loads(f.read_text()) for f in (OUTPUT/'jobs').glob('*.json')]
    rows=[]
    for j in records:
        assert j['network']=='dcsbm' and j['seed'] in SEEDS
        if j['status']!='ok':continue
        rows.append(dict(seed=j['seed'],valid=j['valid'],W=j['all_activity_loss'],G=j['all_within_gini'],Q=j['root']['q'],repost_fraction=j['repost_fraction'],seconds=j['seconds'],**{f'ratio_{k}':v for k,v in enumerate(j['all_neutral_ratios_smoothed'])}))
    data=pd.DataFrame(rows)
    data.to_csv(REPORT/'per_seed.csv',index=False)
    status=dict(status='running',planned=10,successful=len(rows),failed=sum(j['status']!='ok' for j in records),valid_runs=sum(j.get('valid',False) for j in records),updated=time.time())
    if len(records)==10:status['status']='complete' if len(rows)==10 and status['valid_runs']==10 else 'completed_with_issues'
    if rows:
        summary={}
        for metric in ('W','G','Q','repost_fraction','ratio_0','ratio_1','ratio_2','ratio_3'):
            summary[metric+'_mean']=float(data[metric].mean())
            summary[metric+'_sd']=float(data[metric].std(ddof=1)) if len(data)>1 else None
        dump(REPORT/'summary.json',summary)
    dump(REPORT/'status.json',status)
    if len(records)==10:dump(OUTPUT/'COMPLETE.json',status)
    return status


def run():
    params=prepare()
    runner=Explorer(OUTPUT,workers=10,steps=20000,timeout=3600)
    dump(OUTPUT/'RUNNING.json',dict(started=time.time(),pid=os.getpid(),planned=10,seeds=SEEDS))
    print('START ten fresh seeds; DC-SBM lower-cost point 2; steps=20000',flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as pool:
        futures=[pool.submit(runner.run,2,params,'dcsbm',seed) for seed in SEEDS]
        for f in concurrent.futures.as_completed(futures):
            f.result();print(summarize(),flush=True)
    status=summarize();(OUTPUT/'RUNNING.json').unlink(missing_ok=True)
    print('FINISHED',status,flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--run',action='store_true');args=ap.parse_args()
    OUTPUT.mkdir(parents=True,exist_ok=True)
    with (OUTPUT/'manager.lock').open('w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.run:
            try:run()
            except Exception as error:
                dump(OUTPUT/'FAILED.json',dict(error=f'{type(error).__name__}: {error}'));raise
        else:print(json.dumps(prepare(),indent=2))
