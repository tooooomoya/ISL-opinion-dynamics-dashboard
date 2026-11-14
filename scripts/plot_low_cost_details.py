"""Plot selected three-seed lower-cost examples from existing outputs only."""
import os
for key in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[key]='1'
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import networkx as nx

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/mobo_low_cost_20261102'
OUT=ROOT/'docs/report/low-cost-snapshots-2026-11-06'
CONDITIONS=[('hkshuf',4,'HK-shuffled','#427ea8'),('random',2,'Random (ER)','#d89131'),('dcsbm',2,'DC-SBM','#7b62a3')]
BINS=['VL','L','SL','Neutral','SC','C','VC']
MIRROR=[0,1,2,3,2,1,0]


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    jobs=[json.loads(p.read_text()) for p in (SOURCE/'jobs').glob('*.json')]
    target=json.loads((SOURCE/'targets.json').read_text())
    expected=np.array(target['symmetric_neutral']['ratios'])[MIRROR]
    groups={n:sorted([j for j in jobs if j['network']==n and j['point_index']==p],key=lambda j:j['seed']) for n,p,_,_ in CONDITIONS}
    records=[]
    for net,point,label,color in CONDITIONS:
        assert len(groups[net])==3
        for j in groups[net]:
            assert j['status']=='ok' and j['valid'] and j['steps']==20000
            records.append(dict(network=net,point_index=point,seed=j['seed'],W=j['all_activity_loss'],G=j['all_within_gini'],Q=j['root']['q'],repost_fraction=j['repost_fraction'],**{f'ratio_{k}':r for k,r in enumerate(j['all_neutral_ratios_smoothed'])}))
    data=pd.DataFrame(records)
    data.to_csv(OUT/'calibration_per_seed.csv',index=False)
    fig,axes=plt.subplots(2,3,figsize=(15,8),layout='constrained')
    strategy=json.loads((OUT/'strategy_means.json').read_text())
    for i,(net,point,label,color) in enumerate(CONDITIONS):
        d=data[data.network==net]
        ratios=d[[f'ratio_{k}' for k in range(4)]].to_numpy()[:,MIRROR]
        ax=axes[0,i]
        ax.plot(range(7),expected,'o--',color='black',label='Empirical target')
        ax.errorbar(range(7),ratios.mean(0),yerr=ratios.std(0,ddof=1),color=color,marker='o',capsize=3,label='Model mean ± seed SD')
        ax.axhline(1,color='.75',lw=.7)
        ax.set(xticks=range(7),xticklabels=BINS,ylim=(0,2.2),ylabel='Activity per person / neutral activity',title=f'{label} · point {point}\nW loss {d.W.mean():.2f} ± {d.W.std():.2f}')
        ax.grid(alpha=.15)
        if i==0: ax.legend(fontsize=8,loc='lower left')
    for col,(metric,value,title) in enumerate([('G',.684936634894914,'Within-bin activity Gini'),('Q',target['repost']['q'],'Root-attributed repost Q')]):
        ax=axes[1,col]
        for i,(net,_,label,color) in enumerate(CONDITIONS):
            values=data[data.network==net][metric].to_numpy()
            ax.errorbar(i,values.mean(),yerr=values.std(ddof=1),color=color,marker='D',capsize=5)
            ax.scatter(i+np.linspace(-.10,.10,len(values)),values,color=color,s=25)
        ax.axhline(value,color='black',ls='--',label=f'Empirical target {value:.3f}')
        ax.set(xticks=range(3),xticklabels=[c[2] for c in CONDITIONS],title=title,ylabel=metric)
        ax.legend(fontsize=8);ax.grid(axis='y',alpha=.15)
    ax=axes[1,2];left=np.zeros(3)
    for action,color in zip(['Post','Like','Repost','Rewire'],['#2878b5','#e69f00','#17866b','#b279a2']):
        v=np.array([strategy[n]['observed_'+action]*100 for n,_,_,_ in CONDITIONS])
        ax.barh(range(3),v,left=left,color=color,label=action)
        for i,x in enumerate(v):
            if x>=5:ax.text(left[i]+x/2,i,f'{x:.1f}%',ha='center',va='center',color='white',fontsize=9)
        left+=v
    assert np.allclose(left,100)
    ax.set(yticks=range(3),yticklabels=[c[2] for c in CONDITIONS],xlim=(0,100),xlabel='% decisions, final 5,000 steps',title='Observed action choices (diagnostic)')
    ax.legend(ncol=4,fontsize=8,loc='upper center',bbox_to_anchor=(.5,-.17))
    fig.suptitle('Lower-cost exploratory examples · 3 search seeds per condition · 20,000 steps\nSymmetric W ratios; original + repost activity · calibration: final 10,000 steps · not independently confirmed',fontsize=13)
    fig.savefig(OUT/'baseline_low_cost_calibration.png',dpi=180);plt.close(fig)
    fig,axes=plt.subplots(1,3,figsize=(15,5),layout='constrained');metadata={}
    for ax,(net,point,label,color) in zip(axes,CONDITIONS):
        j=groups[net][0]
        run=SOURCE/'runs'/j['key']/f"run_{j['seed']}_id-{j['key']}"
        edges=pd.concat([pd.read_csv(run/'metrics'/f'calibration_root_{s}.csv') for s in (15000,20000)])
        edges=edges.groupby(['source','actor'],as_index=False)['count'].sum()
        directed=nx.from_pandas_edgelist(edges,'source','actor',edge_attr='count',create_using=nx.DiGraph)
        directed=directed.subgraph(max(nx.weakly_connected_components(directed),key=len)).copy()
        assert directed.number_of_edges()==j['root']['edges']
        assert sum(a['count'] for _,_,a in directed.edges(data=True))==j['root']['events']
        graph=nx.Graph()
        for u,v,a in directed.edges(data=True):
            weight=graph[u][v]['weight'] if graph.has_edge(u,v) else 0
            graph.add_edge(u,v,weight=weight+a['count'])
        opinion=pd.read_csv(run/'degrees/agent_snapshot_final.csv').set_index('agentId').intrinsicOpinion
        pos=nx.spring_layout(graph,seed=1,iterations=80,weight='weight',k=.15)
        nx.draw_networkx_edges(graph,pos,ax=ax,alpha=.05,width=.3)
        received=dict(directed.in_degree(weight='count'));nodes=list(graph)
        sizes=5+30*np.log1p([received[n] for n in nodes])/np.log1p(max(received.values()))
        xy=np.array([pos[n] for n in nodes])
        ax.scatter(xy[:,0],xy[:,1],c=opinion.loc[nodes],cmap='coolwarm',vmin=-1,vmax=1,s=sizes,edgecolors='none')
        ax.set_axis_off();ax.set_title(f"{label} · point {point} · seed {j['seed']}\nQ={j['root']['q']:.3f} · {len(nodes):,} agents · {directed.number_of_edges():,} directed pairs",fontsize=10)
        metadata[net]=dict(seed=j['seed'],point_index=point,q=j['root']['q'],nodes=len(nodes),directed_pairs=directed.number_of_edges(),events=j['root']['events'],filtering='largest weak component matching Q; no edge cutoff',layout='weighted undirected projection; arrows omitted',window_steps=[10000,20000])
    fig.suptitle('Root-attributed repost networks used for Q · final 10,000 steps\nAll pairs retained · colour = intrinsic opinion; size = reposts received · lowest seed selected in advance',fontsize=12)
    fig.savefig(OUT/'baseline_low_cost_root_repost.png',dpi=180);plt.close(fig)
    (OUT/'root_repost_metadata.json').write_text(json.dumps(metadata,indent=2)+'\n')
    params=pd.DataFrame({label:groups[net][0]['params'] for net,_,label,_ in CONDITIONS})
    params.to_csv(OUT/'parameters.csv')
    fig,ax=plt.subplots(figsize=(11,9),layout='constrained');ax.axis('off')
    table=ax.table(cellText=[[k]+[f'{params.loc[k,label]:.6g}' for _,_,label,_ in CONDITIONS] for k in params.index],colLabels=['Parameter']+[c[2] for c in CONDITIONS],loc='center',cellLoc='center')
    table.auto_set_font_size(False);table.set_fontsize(11);table.scale(1,1.7)
    ax.set_title('Lower-cost exploratory examples · exact settings saved in parameters.csv\nUniform initial opinions; raw mean identity similarity; 3 seeds × 20,000 steps',fontsize=13,pad=15)
    fig.savefig(OUT/'baseline_low_cost_parameters.png',dpi=180);plt.close(fig)
    print(data.groupby('network').mean(numeric_only=True).to_string())

if __name__=='__main__': main()
