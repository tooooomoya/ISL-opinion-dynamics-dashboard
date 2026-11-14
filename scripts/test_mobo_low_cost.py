"""Checks for lower-cost acquisition bounds, coverage and sequential selection."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from botorch.acquisition.multi_objective.logei import qLogNoisyExpectedHypervolumeImprovement
from botorch.acquisition.multi_objective.objective import GenericMCMultiOutputObjective
from botorch.sampling.normal import SobolQMCNormalSampler

import mobo_low_cost as low


class LowerCostChecks(unittest.TestCase):
    def setUp(self):
        torch.set_default_dtype(torch.double)
        torch.set_num_threads(2)
        rng=np.random.default_rng(7)
        X=rng.uniform(.1,.9,size=(12,19))
        X[:6,[low.R_INDEX,low.W_INDEX]] *= .25
        self.d=pd.DataFrame(X,columns=low.base.U)
        self.d['logW']=1.8+.2*X[:,0]
        self.d['G']=.5+.1*X[:,1]
        self.d['Q']=.43+.02*X[:,2]
        for name in low.base.RESPONSES:
            self.d[name+'_sem2']=.001

    def test_cost_bounds_and_other_dimensions_remain_broad(self):
        params,choices,labels=low.candidate_pool(self.d,[],11,global_count=64,local_count=32,corner_count=16)
        for p in params:
            self.assertGreaterEqual(p['cost_reshare'],0)
            self.assertLessEqual(p['cost_reshare'],.5+1e-12)
            self.assertGreaterEqual(p['cost_rewire'],0)
            self.assertLessEqual(p['cost_rewire'],1+1e-12)
        broad=choices[np.array(labels)=='restricted_sobol']
        for i in [0,2,15,17,18]:
            self.assertLess(float(broad[:,i].min()),.2)
            self.assertGreater(float(broad[:,i].max()),.8)
        self.assertTrue(any(p['cost_reshare']==0 and p['cost_rewire']==0 for p in params))
        keys=[low.base.signature(p) for p in params]
        self.assertEqual(len(keys),len(set(keys)))

    def test_previously_evaluated_setting_is_removed(self):
        first,_,_=low.candidate_pool(self.d,[],12,global_count=8,local_count=8,corner_count=8)
        avoid=str(low.base.signature(first[0]))
        second,_,_=low.candidate_pool(self.d,[avoid],12,global_count=8,local_count=8,corner_count=8)
        self.assertNotIn(avoid,[str(low.base.signature(p)) for p in second])

    def test_reserved_corner_is_selected_with_real_acquisition(self):
        with tempfile.TemporaryDirectory() as directory:
            model,X=low.base.fit_models(self.d,Path(directory),warmup=256,samples=128)
            _,choices,_=low.candidate_pool(self.d,[],13,global_count=8,local_count=8,corner_count=8)
            acquisition=qLogNoisyExpectedHypervolumeImprovement(model,ref_point=low.base.REF,
                X_baseline=X[low.in_region(self.d).to_numpy()],
                objective=GenericMCMultiOutputObjective(low.base.objective),
                sampler=SobolQMCNormalSampler(torch.Size([4]),seed=19),
                marginalize_dim=-3,cache_root=False)
            selected,values=low.choose(acquisition,choices,X,size=3)
            self.assertEqual(selected.shape,(3,19))
            self.assertTrue(torch.isfinite(values).all())
            self.assertLessEqual(float(selected[0,low.R_INDEX]),.025+1e-12)
            self.assertLessEqual(float(selected[0,low.W_INDEX]),.025+1e-12)
            self.assertEqual(selected.unique(dim=0).shape[0],3)
            self.assertIsNone(acquisition.X_pending)


if __name__=='__main__':unittest.main()
