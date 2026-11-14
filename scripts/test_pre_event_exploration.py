"""Checks for observation-window isolation and faithful mixed-parameter design."""
import unittest
import numpy as np
import pandas as pd
from skopt.space import Integer
from bayesian_calibration import BASE, REDUCED_STUDY, search_space
from prepare_pre_event_exploration import activity_targets, points_from_anchors


class PreEventExplorationTests(unittest.TestCase):
    def test_both_targets_ignore_post_event_counts_and_duplicate_labels(self):
        handles=[f'b{b}_{i}' for b in range(1,8) for i in range(2)]
        counts=pd.DataFrame({'2020-01-01':[1,3]*7,'2021-01-07':[1,3]*7,
                             '2021-01-08':[1000000,0]*7,'2022-01-06':[1000000,0]*7},index=handles)
        labels=pd.DataFrame({'handle':handles,'ideological_lean_label':[f'{b} category' for b in range(1,8) for _ in range(2)]})
        labels=pd.concat([labels,labels.iloc[:1]],ignore_index=True)
        target=activity_targets(counts,labels)
        self.assertEqual(target['days'],2)
        self.assertEqual(target['accounts'],14)
        np.testing.assert_allclose(target['means_daily'],[2]*7)
        np.testing.assert_allclose(target['symmetric_seven_bin_ratios'],[1]*7)
        np.testing.assert_allclose(target['within_bin_ginis'],[.25]*7)
        self.assertAlmostEqual(target['mean_within_bin_gini'],.25)
        counts.loc[:,'2021-01-08']=0
        counts.loc[:,'2022-01-06']=0
        self.assertEqual(activity_targets(counts,labels),target)

    def test_design_preserves_real_anchors_and_varies_only_declared_coordinates(self):
        dimensions=search_space(REDUCED_STUDY);names=[d.name for d in dimensions]
        values=[dict(BASE,beta_h=6.55134,q_tau=.03925,dead_after=382),
                dict(BASE,beta_h=8.03725,rec_fraction=.90042,q_eps=.00494,cost_rewire=3.79849,q_tau=.05610,dead_after=28),
                dict(BASE,beta_h=7.20761,rec_fraction=.60318,q_eps=.04525,cost_rewire=1.73479,q_tau=.10772,dead_after=169)]
        anchors={label:[v[k] for k in names] for label,v in zip(['w_q_best','recognition_heavy','gini_matching'],values)}
        rows=points_from_anchors(anchors,dimensions)
        self.assertEqual(len(rows),32)
        self.assertEqual([r['point'] for r in rows[:3]],list(anchors.values()))
        for row in rows:
            for d,v in zip(dimensions,row['point']):
                self.assertTrue(d.low<=v<=d.high)
                if isinstance(d,Integer):self.assertIsInstance(v,int)
            if row['family']=='recognition_x_exploration':
                for k,v in zip(names,row['point']):
                    if k not in ['rec_fraction','q_eps']:self.assertEqual(v,values[1][k])
        midpoint=next(r for r in rows if r['label']=='bridge_w_q_best_gini_matching_0.5')
        self.assertAlmostEqual(midpoint['point'][names.index('q_tau')],np.sqrt(values[0]['q_tau']*values[2]['q_tau']))


if __name__=='__main__':unittest.main()
