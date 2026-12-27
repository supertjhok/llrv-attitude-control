import csv
import unittest

import numpy as np

from delay import delays, reduced
from derivatives import LEADS, tangents
from optimize import build, HERE, Circuit, compile_kernel
from performance import CIN


class OptimizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.kernel=compile_kernel()
        with (HERE/'designs.csv').open() as f:
            cls.boards={int(r['S']):build(r) for r in csv.DictReader(f) if r['goal']=='balanced'}

    def test_no_delay_agrees_with_original(self):
        a=Circuit(self.kernel,seconds=10).run()
        b=Circuit(compile_kernel(delayed=True),seconds=10).run()
        np.testing.assert_array_equal(a.events,b.events)

    def test_delayed_ideal_model(self):
        c=Circuit(self.kernel,200,1e-7,'OPA189','OPA189',seconds=102)
        r=c.run()
        np.testing.assert_allclose(reduced(c,'full'),r.events[:460:2,0],rtol=0,atol=2e-9)
        d=Circuit(compile_kernel(delayed=True),seconds=102)
        d.L.flat[:2]=np.array(delays(c.parts))*c.hz*c.speed
        pure=d.run()
        self.assertLess(abs(pure.events[458,0]-r.events[458,0]),.00002)
        self.assertGreater(abs(r.events[458,0]-Circuit(self.kernel,seconds=102).run().events[458,0]),.025)

    def test_compensated_poles_and_loads(self):
        for s,p,ci,trim in self.boards.values():
            self.assertEqual(sum(trim==5),2)
            for j in (0,2):
                self.assertGreaterEqual(1/(1/p[j][2]+1/p[j+1][1]),1999.99)
            for j,(amp,ri,rf,cf) in enumerate(p):
                inc=ci[j//2] if j%2==0 else 0
                w=2*np.pi*amp.unity*1e6
                inv=10**(-amp.gain/20)
                d=[(cf+CIN+inc)/w,cf+(1/ri+1/rf)/w+(cf+CIN+inc)*inv,1/rf+(1/ri+1/rf)*inv]
                self.assertTrue(np.all(np.roots(d).real<0))

    def test_lead_jacobian(self):
        s,p,ci,_=self.boards[200]
        c=Circuit(self.kernel,s,seconds=102,parts=p,lead=ci)
        for j,label in enumerate(LEADS):
            _,analytic=tangents(c,compile_kernel(tangent=True),label)
            def sample(delta):
                lead=ci.copy()
                lead[j]+=delta*1e-12
                return Circuit(self.kernel,s,seconds=102,parts=p,lead=lead).run().events[:460,0]*1000
            h=.0001
            numeric=(sample(h)-sample(-h))/(2*h)
            self.assertLess(np.max(abs(analytic-numeric)),.01)

    def test_reference_and_optimized_counts(self):
        with (HERE/'tradeoff.csv').open() as f:
            checked=[r for r in csv.DictReader(f) if r['goal']=='balanced']
        self.assertEqual(len(checked),13)
        for row in checked:
            self.assertEqual(int(row['openings_min']),230)
            self.assertEqual(int(row['openings_max']),230)
            self.assertEqual(int(row['extra'])+int(row['missing']),0)


if __name__=='__main__':
    unittest.main()
