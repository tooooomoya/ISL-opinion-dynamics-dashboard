"""Scientific and integration checks for the bounded full-W BO pilot."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from botorch.acquisition.multi_objective.logei import qLogNoisyExpectedHypervolumeImprovement
from botorch.acquisition.multi_objective.objective import GenericMCMultiOutputObjective
from botorch.optim.optimize import optimize_acqf_discrete
from botorch.sampling.normal import SobolQMCNormalSampler

import mobo_full_w_pilot as p


class PilotChecks(unittest.TestCase):
    def setUp(self):
        torch.set_default_dtype(torch.double)
        torch.set_num_threads(2)

    def test_target_errors_are_minimized(self):
        ideal = torch.tensor([[0., p.TARGET_G, p.TARGET_Q]])
        too_large = torch.tensor([[1., p.TARGET_G+.2, p.TARGET_Q+.1]])
        too_small = torch.tensor([[1., p.TARGET_G-.2, p.TARGET_Q-.1]])
        self.assertTrue(torch.equal(p.objective(ideal), torch.zeros(1, 3)))
        self.assertTrue((p.objective(too_large) < p.objective(ideal)).all())
        self.assertTrue(torch.allclose(p.objective(too_large), p.objective(too_small)))

    def test_canonical_inputs_precede_acquisition(self):
        a = p.decode(np.full(19, .5))
        a.update(recog_mix=0., recog_lambda=.3, feed_u=0., feed_v=.1, fy_beta=30.)
        b = dict(a, recog_lambda=8., feed_v=.9, fy_beta=2.)
        self.assertEqual(p.signature(a), p.signature(b))
        c = p.canonical(a)
        for name in ['dead_after', 'feed_capacity', 'start_deg']:
            self.assertIsInstance(c[name], int)

    def test_mixed_gp_acquisition_and_integer_candidates(self):
        rng = np.random.default_rng(7)
        X = rng.uniform(.1, .9, size=(12, 19))
        d = pd.DataFrame(X, columns=p.U)
        d['logW'] = 1.8+.2*X[:, 0]
        d['G'] = .5+.1*X[:, 1]
        d['Q'] = .43+.02*X[:, 2]
        for response in p.RESPONSES:
            d[response+'_sem2'] = .001
        with tempfile.TemporaryDirectory() as tmp:
            model, observed = p.fit_models(d, Path(tmp), warmup=32, samples=32)
            params, candidates, _ = p.pool(d, 9, n_global=8, n_local=8)
            acq = qLogNoisyExpectedHypervolumeImprovement(model, ref_point=p.REF,
                X_baseline=observed, objective=GenericMCMultiOutputObjective(p.objective),
                sampler=SobolQMCNormalSampler(torch.Size([4]), seed=17),
                prune_baseline=True, marginalize_dim=-3, cache_root=False)
            selected, values = optimize_acqf_discrete(acq, q=2, choices=candidates,
                                                    unique=True, max_batch_size=4)
            self.assertEqual(selected.shape, (2, 19))
            self.assertTrue(torch.isfinite(values).all())
            self.assertFalse(torch.equal(selected[0], selected[1]))
            for x in selected:
                distances = (candidates-x).abs().sum(-1)
                idx = int(distances.argmin())
                self.assertEqual(float(distances[idx]), 0.)
                for name in ['dead_after', 'feed_capacity', 'start_deg']:
                    self.assertIsInstance(params[idx][name], int)


if __name__ == '__main__':
    unittest.main()
