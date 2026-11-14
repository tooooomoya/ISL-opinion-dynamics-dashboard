"""Plot and freeze the confirmed calibration baselines; no simulations."""
import os
for key in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[key] = '1'

import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import networkx as nx

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'results/mobo_full_w_confirmation_20261102'
SUMMARY = ROOT/'docs/report/full-w-confirmation-2026-11-02'
OUT = ROOT/'docs/report/confirmed-baseline-2026-11-02'
NETWORKS = [('hkshuf','HK-shuffled','#427ea8'), ('random','Random (ER)','#d89131'), ('dcsbm','DC-SBM','#7b62a3')]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    seeds = pd.read_csv(SUMMARY/'per_seed.csv')
    summary = pd.read_csv(SUMMARY/'confirmation_summary.csv').set_index('network')
    strategy = json.loads((OUT/'strategy_means.json').read_text())
    target = json.loads((SOURCE/'targets.json').read_text())
    folded = np.asarray(target['symmetric_neutral']['ratios'])
    mirrored = [0, 1, 2, 3, 2, 1, 0]
    target_seven = folded[mirrored]
    fig, axes = plt.subplots(2, 3, figsize=(15, 8), layout='constrained')
    for i, (net, label, color) in enumerate(NETWORKS):
        d = seeds[seeds.network == net]
        assert len(d) == 10 and d.seed.nunique() == 10 and d.valid.all()
        ratios = d[[f'ratio_{j}' for j in range(4)]].to_numpy()[:, mirrored]
        ax = axes[0, i]
        ax.plot(range(7), target_seven, 'o--', color='black', lw=1.5, ms=4, label='Empirical target')
        ax.errorbar(range(7), ratios.mean(0), yerr=ratios.std(0, ddof=1),
                    color=color, marker='o', lw=2, capsize=3, label='Model mean ± seed SD')
        ax.axhline(1, color='.75', lw=.7)
        ax.set(xticks=range(7), xticklabels=['VL','L','SL','Neutral','SC','C','VC'],
               ylim=(0, 2.1), ylabel='Activity per person / neutral activity',
               title=f'{label}\nFull W loss: {summary.loc[net,"W_mean"]:.2f} ± {summary.loc[net,"W_sd"]:.2f}')
        ax.grid(alpha=.15)
        if i == 0:
            ax.legend(fontsize=8, loc='lower left')
    for col, (metric, expected, title) in enumerate([
        ('G', .684936634894914, 'Within-bin activity inequality'),
        ('Q', target['repost']['q'], 'Root-attributed repost network')]):
        ax = axes[1, col]
        for i, (net, label, color) in enumerate(NETWORKS):
            d = seeds[seeds.network == net][metric].to_numpy()
            ax.errorbar(i, d.mean(), yerr=d.std(ddof=1), capsize=5, color=color,
                        marker='D', ms=8, lw=2, zorder=4)
            ax.scatter(i+np.linspace(-.15,.15,len(d)), d, color=color, s=18, zorder=3)
        ax.axhline(expected, color='black', ls='--', lw=1.3, label=f'Empirical target {expected:.3f}')
        ax.set(xticks=range(3), xticklabels=[x[1] for x in NETWORKS],
               ylabel='Mean of seven within-bin Ginis' if metric=='G' else 'Weighted directed modularity Q',
               title=title, ylim=(.5,.76) if metric=='G' else (.25,.53))
        ax.legend(fontsize=8, loc='lower left'); ax.grid(axis='y',alpha=.15)
    ax = axes[1,2]
    colors=['#2878b5','#e69f00','#17866b','#b279a2']
    left=np.zeros(3)
    for action, color in zip(['Post','Like','Repost','Rewire'],colors):
        values=np.array([strategy[n]['observed_'+action]*100 for n,_,_ in NETWORKS])
        ax.barh(range(3), values, left=left, color=color, label=action, edgecolor='white')
        for i, value in enumerate(values):
            if value>=5:
                ax.text(left[i]+value/2,i,f'{value:.0f}%',ha='center',va='center',color='white',fontsize=9)
        left+=values
    assert np.allclose(left,100)
    ax.set(yticks=range(3),yticklabels=[x[1] for x in NETWORKS],xlim=(0,100),
           xlabel='% decisions, final 5,000 steps',title='Observed action choices (diagnostic)')
    ax.legend(ncol=4,fontsize=8,loc='upper center',bbox_to_anchor=(.5,-.17))
    fig.suptitle('Confirmed calibration baselines · 10 fresh seeds per condition · 20,000 steps\n'
                 'Symmetric W ratios; combined original + repost activity · calibration window: final 10,000 steps',fontsize=14)
    fig.savefig(OUT/'baseline_confirmed_calibration.png',dpi=180)
    plt.close(fig)
    finalists=json.loads((SOURCE/'finalists.json').read_text())
    registry=dict(baseline_id='confirmed-full-W-20261102', status='frozen_confirmed_baseline',
        scientific_status='Partial fit: stable within-bin inequality; full W trough not reproduced.',
        source_run=str(SOURCE.relative_to(ROOT)), seeds=sorted(seeds.seed.unique().tolist()),
        steps=20000,init_dist='uniform',fit_mode='raw',further_simulations_scheduled=False,
        empirical_window='2020-01-01 through 2021-01-07',conditions=[])
    for p in finalists:
        n=p['network'];r=summary.loc[n]
        rec=p['params']['rec_fraction'];s=math.sqrt(p['params']['feed_u']);v=p['params']['feed_v']
        registry['conditions'].append(dict(network=n,params=p['params'],
            derived=dict(w_rec=10*rec,w_fit=10*(1-rec),chrono_share=1-s,
                         foryou_share=s*v,trend_share=s*(1-v)),
            source=p['origin'],confirmation={k:float(r[k]) for k in summary.columns if isinstance(r[k],(float,int,np.number))}))
    (OUT/'baseline_conditions.json').write_text(json.dumps(registry,indent=2)+'\n')
    # Matching repost graph for the Q objective, with all pairs retained.
    fig, axes=plt.subplots(1,3,figsize=(15,5),layout='constrained')
    graph_meta={}
    for ax,(net,label,color) in zip(axes,NETWORKS):
        jobs=[json.loads(f.read_text()) for f in (SOURCE/'jobs').glob('*.json')]
        job=min([j for j in jobs if j['network']==net],key=lambda j:j['seed'])
        run=SOURCE/'runs'/job['key']/f"run_{job['seed']}_id-{job['key']}"
        edges=pd.concat([pd.read_csv(run/'metrics'/f'calibration_root_{step}.csv') for step in [15000,20000]])
        edges=edges.groupby(['source','actor'],as_index=False)['count'].sum()
        directed=nx.from_pandas_edgelist(edges,'source','actor',edge_attr='count',create_using=nx.DiGraph)
        component=max(nx.weakly_connected_components(directed),key=len)
        directed=directed.subgraph(component).copy()
        assert directed.number_of_edges()==job['root']['edges']
        assert sum(v['count'] for _,_,v in directed.edges(data=True))==job['root']['events']
        graph=nx.Graph()
        for u,v,a in directed.edges(data=True):
            weight=graph[u][v]['weight'] if graph.has_edge(u,v) else 0
            graph.add_edge(u,v,weight=weight+a['count'])
        opinion=pd.read_csv(run/'degrees/agent_snapshot_final.csv').set_index('agentId').intrinsicOpinion
        pos=nx.spring_layout(graph,seed=1,iterations=80,weight='weight',k=.15)
        nx.draw_networkx_edges(graph,pos,ax=ax,alpha=.05,width=.3)
        received=dict(directed.in_degree(weight='count'))
        nodes=list(graph)
        sizes=5+30*np.log1p([received[n] for n in nodes])/np.log1p(max(received.values()))
        xy=np.array([pos[n] for n in nodes])
        ax.scatter(xy[:,0],xy[:,1],c=opinion.loc[nodes],cmap='coolwarm',vmin=-1,vmax=1,
                   s=sizes,edgecolors='none')
        ax.set_axis_off()
        ax.set_title(f"{label} · seed {job['seed']}\nQ={job['root']['q']:.3f} · {len(nodes):,} agents · {directed.number_of_edges():,} directed pairs",fontsize=10)
        graph_meta[net]=dict(seed=job['seed'],q=job['root']['q'],nodes=len(nodes),
            directed_pairs=directed.number_of_edges(),events=job['root']['events'],
            filtering='largest weak component, exactly matching Q; no edge-weight cutoff',
            layout='weighted undirected projection; arrows omitted',window_steps=[10000,20000])
    fig.suptitle('Root-attributed repost networks used for calibration · final 10,000 steps\n'
                 'All pairs retained · node colour = intrinsic opinion, size = reposts received · lowest seed selected in advance',fontsize=12)
    fig.savefig(OUT/'baseline_confirmed_root_repost.png',dpi=180)
    plt.close(fig)
    (OUT/'root_repost_metadata.json').write_text(json.dumps(graph_meta,indent=2)+'\n')
    print('Saved calibration figure and frozen baseline registry:',OUT)


if __name__=='__main__':
    main()
