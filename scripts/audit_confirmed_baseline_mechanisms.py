"""Read-only action-policy and topology audit of confirmed versus old baselines."""
from pathlib import Path
import json
import math
import subprocess

import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'results/mobo_full_w_confirmation_20261102'
OUT=ROOT/'docs/report/confirmed-baseline-mechanism-audit-2026-11-02'
ACTIONS=['nPost','nLike','nReshare','nRewire']


def analyze(folder, label, network, seed):
    actions=pd.read_csv(folder/'metrics/agent_actions.csv')
    end=int(actions.step.max());tail=actions[actions.step>end-5000]
    counts=tail[ACTIONS].sum();decisions=int(counts.sum())
    gaps=pd.read_csv(folder/'metrics/choice_gap.csv')
    offered=int(gaps[gaps.step>end-5000].offered.sum())
    # POST and REWIRE are always offered in these non-intervention runs.
    # Therefore no decision has k<2, and LearningLog counts all offered actions.
    missing=4*decisions-offered
    assert missing>=0
    q=pd.read_csv(folder/'degrees/q_table_final.csv').query('state==0')
    initial=pd.read_csv(folder/'degrees/edges_t0.csv')
    final=pd.read_csv(folder/'degrees/edges_final.csv')
    first=set(map(tuple,initial[['follower','followee']].to_numpy()))
    last=set(map(tuple,final[['follower','followee']].to_numpy()))
    s0=pd.read_csv(folder/'degrees/agent_snapshot_t0.csv')
    sf=pd.read_csv(folder/'degrees/agent_snapshot_final.csv')
    record=dict(condition=label,network=network,seed=seed,tail_decisions=decisions,
        missing_offers=missing,all_four_always_offered=missing==0,
        reshare_availability_lower_bound=max(0,1-missing/decisions),
        gated_like_share=float(tail.nLikeGated.sum()/decisions),
        median_like_minus_reshare_Q=float(np.median(q.qLike-q.qReshare)),
        median_like_minus_rewire_Q=float(np.median(q.qLike-q.qRewire)),
        original_edge_endpoint_overlap=len(first&last)/len(first),
        lifetime_rewire_choices=int(actions.nRewire.sum()),initial_edges=len(first),
        initial_max_indegree=int(s0.followerCount.max()),final_max_indegree=int(sf.followerCount.max()),
        initial_top31_mean=float(np.sort(s0.followerCount)[-31:].mean()))
    for key in ACTIONS:
        record[key+'_share']=float(counts[key]/decisions)
    return record


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    records=[]
    for f in sorted((SOURCE/'jobs').glob('*.json')):
        j=json.loads(f.read_text())
        folder=SOURCE/'runs'/j['key']/f"run_{j['seed']}_id-{j['key']}"
        records.append(analyze(folder,'confirmed',j['network'],j['seed']))
    # Old standing Random baseline: actual source of baseline_random.png.
    for feed in ['chrono','foryou','trend']:
        folders=sorted((ROOT/f'results/rsearch/baseline_random_{feed}').glob('run_*'))
        assert len(folders)==10
        for folder in folders:
            seed=int(folder.name.split('_')[1])
            records.append(analyze(folder,'old_random_'+feed,'random',seed))
    data=pd.DataFrame(records)
    data.to_csv(OUT/'per_seed.csv',index=False)
    means=data.groupby(['condition','network']).mean(numeric_only=True)
    means.to_csv(OUT/'condition_means.csv')
    conditions=json.loads((SOURCE/'finalists.json').read_text())
    original=dict(beta_h=3.,like_max_dist=1.,q_eta=.1,q_tau=.1,q_eps=.05,q_init=10.,
        w_fit=5.,w_rec=5.,cost_post=.5,cost_reshare=.25,cost_rewire=1.,recog_mix=.5,
        recog_lambda=2.,dead_after=50,access_prob=.1,feed_capacity=10,fy_beta=10.,start_deg=15)
    columns={"old_standing":original}
    for c in conditions:
        p=c['params'];rec=p['rec_fraction']
        columns[c['network']]={**p,'w_fit':10*(1-rec),'w_rec':10*rec}
    comparison=pd.DataFrame(columns).loc[list(original)]
    comparison.index.name='parameter'
    comparison.to_csv(OUT/'parameter_comparison.csv')
    policy=[]
    for c in conditions:
        n=c['network'];p=c['params'];r=means.loc[('confirmed',n)]
        policy.append(dict(network=n,epsilon_over_four=p['q_eps']/4,
            observed_reshare=r.nReshare_share,observed_rewire=r.nRewire_share,
            all_four_always_offered=bool(data[(data.condition=='confirmed')&(data.network==n)].all_four_always_offered.all()),
            one_like_weighted_recognition=p['rec_fraction']*10*(p['recog_mix']*(1-math.exp(-1/p['recog_lambda']))+
                (1-p['recog_mix'])*math.log(2)/math.log(1001))))
    pd.DataFrame(policy).to_csv(OUT/'exploration_floor.csv',index=False)
    verified={}
    for relative in ['agent/Post.java','admin/AdminOptim.java']:
        old=subprocess.check_output(['git','show','1e62909:src/'+relative],cwd=ROOT)
        frozen=(SOURCE/'source'/relative).read_bytes()
        verified[relative]=dict(exactly_matches_20261026_commit=old==frozen)
        assert old==frozen
    (OUT/'code_verification.json').write_text(json.dumps(verified,indent=2)+'\n')
    print(means[['nReshare_share','nRewire_share','gated_like_share','original_edge_endpoint_overlap']].round(5).to_string())
    print(pd.DataFrame(policy).to_string(index=False))


if __name__=='__main__':main()
