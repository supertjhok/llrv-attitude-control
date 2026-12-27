import unittest
from sweep import Circuit, compile_kernel, match, pulses, SIZES
from loop import HERE
import numpy as np
import sys
sys.path.insert(0,str(HERE.parents[1]))
from llrv import simulate


class LoopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.k = compile_kernel()

    def test_matches_original_pilot_with_fractional_edges(self):
        r = Circuit(self.k).run(stride=1)
        x, edges = [], []
        state = 0
        for row in simulate(duration=100):
            x.append((row.attitude,row.rate,row.rocket))
            if row.valve!=state:
                edges.append((row.time_s,row.valve))
                state = row.valve
        np.testing.assert_allclose(r.trajectory,x,atol=2e-8,rtol=0)
        edges=np.array(edges)
        np.testing.assert_array_equal(edges[:,1],r.events[:,1])
        delay=edges[:,0]-r.events[:,0]
        self.assertTrue(np.all((delay>=-1e-9)&(delay<=.00050001)))
        self.assertEqual(len(pulses(r.events)),230)
        self.assertTrue(np.isnan(pulses(r.events)[-1,2]))

    def test_direction_and_gap(self):
        ref=np.array([[1,1],[1.43,-1],[1.86,1],[2.29,-1],[2.72,1]])
        x=ref.astype(float).copy()
        x[:,0]+=np.arange(len(x))*.1
        np.testing.assert_array_equal(match(ref,x)[0],np.arange(5))
        x=np.delete(ref,2,axis=0)
        ids,extra=match(ref,x)
        np.testing.assert_array_equal(ids,[0,1,-1,2,3])
        self.assertEqual(extra,0)
        ids,extra=match(x,ref)
        self.assertEqual(extra,1)
        np.testing.assert_array_equal(ids,[0,1,3,4])
        y=ref.copy()
        y[1,1]=1
        self.assertEqual(match(ref,y)[0][1],-1)

    def test_clock_does_not_rescale_ideal_trajectory(self):
        a=Circuit(self.k,1,seconds=10).run()
        b=Circuit(self.k,10000,seconds=10).run()
        np.testing.assert_allclose(a.events,b.events,atol=1e-9,rtol=0)

    def test_random_modes(self):
        c=Circuit(self.k,200,100e-9,'OPA189','OPA189',seconds=6)
        a=c.run(210,'both')
        np.testing.assert_array_equal(a.trajectory,c.run(210,'both').trajectory)
        for mode in ('noise','spread','both'):
            self.assertTrue(np.any(c.run(212,mode).trajectory!=c.run(211,mode).trajectory))
        self.assertLess(a.peaks.max(),2)

    def test_guard_and_convergence(self):
        values=[]
        for hz in [2000,4000]:
            ref=Circuit(self.k,hz=hz,seconds=102).run()
            c=Circuit(self.k,1000,SIZES[1000]*1e-9,'OPA828','OPA828',hz=hz,seconds=102)
            r=c.run()
            self.assertTrue(ref.events[458,0]<100<r.events[458,0])
            values.append(r.events[458,0]-ref.events[458,0])
        self.assertLess(abs(values[1]-values[0]),.00002)


if __name__=='__main__':
    unittest.main()
