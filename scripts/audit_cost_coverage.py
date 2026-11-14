"""Audit evaluated cost ranges without launching simulations."""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/report/cost-coverage-audit-2026-11-02'
NETWORKS=['hkshuf','random','dcsbm']


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    het=pd.read_csv(ROOT/'docs/report/existing-heterogeneity-search-2026-10-30/per_seed_heterogeneity.csv').set_index('key')
    records=[]
    locations=[('sobol',ROOT/'results/mobo_sobol_20261030')]
    locations += [('earlier_raw',ROOT/'results/calibration_raw_reduced_20261029'/n) for n in NETWORKS]
    locations += [('bo_pilot',ROOT/'results/mobo_full_w_pilot_20261102')]
    for stage,folder in locations:
        for f in sorted((folder/'jobs').glob('*.json')):
            j=json.loads(f.read_text())
            if j['status']!='ok' or j['steps']!=20000:
                continue
            if stage=='earlier_raw':
                if j['key'] not in het.index:
                    continue
                net,condition,p=folder.name,str(het.loc[j['key'],'condition']),j['tokens']
                g=float(het.loc[j['key'],'all_within_gini'])
            else:
                net,condition,p=j['network'],str(j['point_index']),j['params']
                g=j['all_within_gini']
            records.append(dict(network=net,stage=stage,condition=condition,seed=j['seed'],
                valid=j['valid'],W=j['all_activity_loss'],logW=np.log(j['all_activity_loss']),
                G=g,Q=j['root']['q'],cost_post=p['cost_post'],
                cost_reshare=p['cost_reshare'],cost_rewire=p['cost_rewire']))
    seeds=pd.DataFrame(records)
    data=seeds.groupby(['network','stage','condition']).agg(seeds=('seed','nunique'),valid=('valid','all'),
        W_mean=('W','mean'),logW=('logW','mean'),G=('G','mean'),Q=('Q','mean'),
        cost_post=('cost_post','first'),cost_reshare=('cost_reshare','first'),cost_rewire=('cost_rewire','first')).reset_index()
    data['W_geometric']=np.exp(data.logW)
    assert (data.groupby('network').size()==326).all()
    regions=[('reshare_le_0.25',.25,None),('reshare_le_0.5',.5,None),('rewire_le_1',None,1),
             ('joint_0.25_1',.25,1),('joint_0.5_1',.5,1),('joint_0.5_2',.5,2),('joint_0.05_0.1',.05,.1)]
    coverage=[]
    for (net,stage),d in data.groupby(['network','stage']):
        for name,reshare,rewire in regions:
            mask=pd.Series(True,index=d.index)
            if reshare is not None: mask &= d.cost_reshare<=reshare+1e-12
            if rewire is not None: mask &= d.cost_rewire<=rewire+1e-12
            sub=d[mask]
            coverage.append(dict(network=net,stage=stage,region=name,settings=len(sub),
                valid_settings=int(sub.valid.sum()),simulations=int(sub.seeds.sum())))
    data.to_csv(OUT/'evaluated_conditions.csv',index=False)
    pd.DataFrame(coverage).to_csv(OUT/'coverage_counts.csv',index=False)
    low=data[(data.cost_reshare<=.5)&(data.cost_rewire<=1)&data.valid].copy()
    low.to_csv(OUT/'lower_cost_conditions.csv',index=False)
    # Illustrative tolerance screen, not a new objective or acceptance criterion.
    near=low[(abs(low.G-.684936634894914)<=.1)&(abs(low.Q-.4783239903469115)<=.05)]
    near.to_csv(OUT/'lower_cost_gini_Q_examples.csv',index=False)
    fig,axes=plt.subplots(1,3,figsize=(13,4.5),layout='constrained')
    for ax,net in zip(axes,NETWORKS):
        ax.add_patch(Rectangle((0,0),.5,1,facecolor='#80caa2',alpha=.2,edgecolor='none'))
        for stage,marker,color,label,size in [('sobol','o','#9a9a9a','Sobol: 256 settings',12),
                ('earlier_raw','^','#3282b8','Earlier raw: 64 settings',23),
                ('bo_pilot','*','#c64e46','BO pilot: 6 settings',100)]:
            d=data[(data.network==net)&(data.stage==stage)]
            ax.scatter(d.cost_reshare,d.cost_rewire,s=size,marker=marker,c=color,alpha=.7,label=label)
        ax.axvline(.25,color='.4',ls=':',lw=.8)
        ax.axvline(.5,color='#428b5f',ls='--',lw=.8)
        ax.axhline(1,color='#428b5f',ls='--',lw=.8)
        ax.set(xlim=(-.03,2.05),ylim=(-.05,4.1),xlabel='Reshare cost',ylabel='Rewire cost',title=net)
        ax.grid(alpha=.1)
    axes[0].legend(fontsize=7,loc='upper left')
    fig.suptitle('Evaluated cost settings · shaded: reshare ≤0.5 and rewire ≤1\n'
                 'Other parameters vary; shared Sobol settings across networks are not independent cost designs',fontsize=11)
    fig.savefig(OUT/'cost_coverage.png',dpi=170)
    plt.close(fig)
    print(pd.DataFrame(coverage).query("network=='hkshuf'")[['stage','region','settings','simulations']].to_string(index=False))
    print('Saved:',OUT)


if __name__=='__main__':main()
