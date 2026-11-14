"""Write final matched-comparison tables and the native baseline figure configuration."""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/report/dcsbm2-feed-substitution-2026-11-12'


def main():
    status = json.loads((OUT / 'status.json').read_text())
    assert status['status'] == 'complete' and status['successful'] == 50 and status['failed'] == 0
    d = pd.read_csv(OUT / 'per_seed.csv')
    assert len(d) == 50 and not d.duplicated(['condition', 'seed']).any()
    design = json.loads((OUT / 'design.json').read_text())
    cs = design['conditions']
    for c in cs:
        a = d[d.condition == c['id']]
        assert set(a.seed) == set(design['seeds']) and len(a) == 10
        assert a.follow_same_sign_t0.between(0, 1).all()
        assert a.follow_same_sign_final.between(0, 1).all()
        assert a.repost_same_sign.between(0, 1).all()
        if c['fy_slots'] == 0:
            assert (a.delivered_ForYou == 0).all()
        if c['trend_slots'] == 0:
            assert (a.delivered_Trend == 0).all()
        shares = a[['delivered_ForYou_share', 'delivered_Trend_share', 'delivered_Chrono_share']].sum(axis=1)
        assert np.allclose(shares, 1)
    s = d.groupby('condition').mean(numeric_only=True)
    diffs = pd.read_csv(OUT / 'paired_contrasts.csv')
    lines = ['# DC-SBM point 2: matched feed comparison results', '',
             'Completed all 40 new simulations plus ten reused baseline runs: ten paired seeds per condition, 20,000 steps each. '
             'All parameters remain fixed apart from the Trend-to-For-You allocation and the explicit For You sharpness factor. '
             'Every condition retains two chronological slots. Initial agent fields match exactly except for platform estimates that are initialized only with For You; directed follow edges match byte-for-byte within each paired seed.', '',
             '## Main findings', '',
             'In this fitted setting, personalized For You removes the bilateral extreme activity advantage, increases absolute publication activity for both extremes and neutrals, '
             'and distributes recognition and received likes less unequally. Neutral publication activity rises faster than extreme activity. '
             'Same-side follow ties increase, while same-side root reposting stays near its already high baseline. '
             'Thus stronger structural segregation does not imply greater relative extreme vocality.', '',
             'The unpersonalized stream controls also reduce the extreme advantage. Added personalization reduces it further at both replacement levels: '
             'the paired 95% bootstrap intervals for both left/right ratio changes versus the corresponding beta=0 control are below zero. '
             'These conclusions concern DC-SBM point 2, this implementation and the tested 20k horizon; they are not a general claim about personalized recommenders.', '',
             '## Extreme activity and segregation', '',
             '| Feed allocation / sharpness | Left extreme / neutral | Right extreme / neutral | Both extremes elevated | Same-side follow edges | Same-side root reposts |',
             '|---|---:|---:|---:|---:|---:|']
    for c in cs:
        a = d[d.condition == c['id']]
        r = s.loc[c['id']]
        lines.append(f"| {c['label']} | {r.ratio_0:.3f} | {r.ratio_6:.3f} | {int(a.both_extremes.sum())}/10 | {100*r.follow_same_sign_final:.1f}% | {100*r.repost_same_sign:.1f}% |")
    lines += ['', 'Activity uses original plus repost publications per person, final 10,000 steps, normalized by neutral within each seed and then equally averaged. '
              'Both-extremes counts require both extreme bins separately above neutral in the same seed. '
              'Follow edges use the full final directed graph; root reposts use all event weights, final 10,000 steps. '
              'Structural segregation does not measure opinion change, which is disabled.', '',
              '## Absolute publication activity', '',
              '| Feed allocation / sharpness | Left extreme | Neutral | Right extreme |',
              '|---|---:|---:|---:|']
    for c in cs:
        r = s.loc[c['id']]
        lines.append(f"| {c['label']} | {1000*r.rate_0:.2f} | {1000*r.rate_3:.2f} | {1000*r.rate_6:.2f} |")
    lines += ['', 'Units: original-plus-repost publications per person per 1,000 simulation steps, final 10,000 steps. '
              'These absolute rates distinguish reduced extreme advantage from reduced extreme activity: the ratio can fall because neutral activity rises faster.', '',
              '## Recognition and attention concentration', '',
              '| Feed allocation / sharpness | Recognition Gini | Recognition top 1% share | Received-like Gini | Received-like top 1% share | Mean recognition |',
              '|---|---:|---:|---:|---:|---:|']
    for c in cs:
        r = s.loc[c['id']]
        lines.append(f"| {c['label']} | {r.recognition_gini:.3f} | {100*r.recognition_top1:.1f}% | {r.likes_received_gini:.3f} | {100*r.likes_received_top1:.1f}% | {r.recognition_mean:.3f} |")
    lines += ['', 'Recognition is the bounded/saturating reward level recorded at each agent’s last visit in the final snapshot. '
              'Received likes are counts credited to immediate original/copy authors in the final 5,000 steps. '
              'Both measures include all 1,000 agents, including zeros. A decline in concentration can reflect more agents obtaining attention, changes in total activity, or saturation; it is not an unqualified welfare improvement.', '',
              '## Paired treatment effects', '',
              'Changes below are treatment minus control, matched by simulation seed. Brackets are 95% percentile bootstrap intervals over the ten seed differences '
              '(20,000 resamples, fixed analysis RNG). Ratios are dimensionless; segregation changes are percentage points. '
              'These finite-seed intervals describe the tested model conditions, not empirical uncertainty or a general platform effect.', '',
              '| Treatment minus control | Left extreme ratio | Right extreme ratio | Same-side follow edges (pp) | Same-side root reposts (pp) | Recognition Gini | Received-like Gini |',
              '|---|---:|---:|---:|---:|---:|---:|']
    contrast_pairs = [(c['id'], 'baseline') for c in cs if c['id'] != 'baseline'] + [('fy16_beta10', 'fy16_beta0'), ('fy33_beta10', 'fy33_beta0')]
    names = {c['id']: c['label'] for c in cs}
    for treatment, control in contrast_pairs:
        parts = []
        for metric, scale in [('ratio_0', 1), ('ratio_6', 1), ('follow_same_sign_final', 100), ('repost_same_sign', 100), ('recognition_gini', 1), ('likes_received_gini', 1)]:
            a = diffs[(diffs.treatment == treatment) & (diffs.control == control) & (diffs.metric == metric)]
            assert len(a) == 1 and int(a.iloc[0].pairs) == 10
            r = a.iloc[0]
            parts.append(f'{scale*r.paired_mean_change:+.3f} [{scale*r.bootstrap_low:+.3f}, {scale*r.bootstrap_high:+.3f}]')
        lines.append('| ' + names[treatment] + ' minus ' + names[control] + ' | ' + ' | '.join(parts) + ' |')
    lines += ['', 'The beta=0 stream control removes opinion-based scoring while retaining For You candidate selection, reach, notification and deduplication rules. '
              'Beta=10 versus beta=0 at a fixed slot allocation therefore estimates the incremental effect of personalization in this implementation. '
              'Comparisons against baseline include the entire stream substitution. Actual delivered composition is sampled at 100-step log checkpoints; empty slots and candidate overlap can alter delivered shares.', '',
              '## Validation and files', '',
              f"All 50 simulations completed successfully; {int(d.valid_for_calibration.sum())}/50 met the prior calibration realism criterion. "
              'Successful intervention outcomes were retained regardless of that criterion. Java invariant markers were checked by the frozen runner. '
              'Slot allocations, unchanged parameters, frozen source/class hashes and paired initial states were checked; summary ranges and delivered-feed identities were verified.', '',
              '- `feed_substitution_results.png`: activity, segregation, recognition concentration and delivered composition.',
              '- `per_seed.csv`, `summary.csv`, `paired_contrasts.csv`: complete numeric results.',
              '- `baseline_feed_substitution_fit.png`: full native baseline-style sheet for baseline and the two personalized replacement levels.',
              '- `design.json` and `README.md`: exact settings, provenance and prospective definitions.', '']
    (OUT / 'results.md').write_text('\n'.join(lines))
    cols = []
    for cid in ('baseline', 'fy16_beta10', 'fy33_beta10'):
        c = next(c for c in cs if c['id'] == cid)
        a = d[d.condition == cid].sort_values('seed')
        cols.append(dict(label=c['label'], dead_after=c['params']['dead_after'], fit_mode='raw',
                         representative_seed=int(a.iloc[0].seed), runs=[str(ROOT / p) for p in a.run_dir]))
    (OUT / 'baseline_columns.json').write_text(json.dumps(cols, indent=2) + '\n')
    print('Validated all 50 evaluations; saved results.md and baseline_columns.json')


if __name__ == '__main__':
    main()
