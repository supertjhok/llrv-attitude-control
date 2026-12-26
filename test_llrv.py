"""Tests use the standard library and numerical anchors from the Simulink runs."""
import unittest
from llrv import Parameters, simulate, relay, stick, mean_stick, jet_segments


class Dynamics(unittest.TestCase):
    def test_zero_and_sign_symmetry(self):
        for pilot in (True, False):
            positive, negative, still = (
                simulate(Parameters(pilot=pilot, command=k), duration=4, dt=.001)
                for k in (1, -1, 0))
            for a, b, z in zip(positive, negative, still):
                self.assertEqual(a.attitude, -b.attitude)
                self.assertEqual(a.rate, -b.rate)
                self.assertFalse(any(z[1:]))

    def test_breakout(self):
        p = Parameters()
        self.assertEqual(stick(-.2, p), 0)
        self.assertAlmostEqual(stick(.3, p), .3)
        self.assertAlmostEqual(mean_stick(0, .4, p), .15)
        self.assertAlmostEqual(mean_stick(-.4, .4, p), 0)
        self.assertEqual([relay(x,.2) for x in [-1,-.2,0,.2,1]], [-1,0,0,0,1])
        parts = list(jet_segments(-1, 1, .2))
        self.assertEqual([state for _,state in parts], [-1,0,1])
        self.assertAlmostEqual(sum(h for h,_ in parts), 1)

    def test_delays(self):
        for pilot in (True,False):
            rows = list(simulate(Parameters(pilot=pilot), duration=1.25, dt=.001))
            start = next(i for i,s in enumerate(rows) if s.stick)
            command = next(i for i,s in enumerate(rows) if s.thruster)
            valve = next(i for i,s in enumerate(rows) if s.valve)
            self.assertEqual(start, 1100 if pilot else 1000)
            self.assertEqual(valve-command,40)
            self.assertEqual(rows[valve-1].rocket,0)
            self.assertGreater(rows[valve].rocket,0)

    def test_rate_reference(self):
        expected={1.1:.01907817,1.25:.15197066,1.5:.40108034,2:.89719646,
                  2.2:.92939924,3:.93000006,10:.93000006}
        for s in simulate(Parameters(pilot=False)):
            if s.time_s in expected:
                self.assertAlmostEqual(s.rate,expected.pop(s.time_s),delta=1e-5)
        self.assertFalse(expected)

    def test_pilot_reference(self):
        expected={1.5:.04815169,2:.27159237,3:.529376,5:.78258866,7:.92179136,
                  10:.98391323,25:.98856965,50:.99479849,75:1.00155285,100:1.00821924}
        tail=[]
        for s in simulate(duration=100):
            if s.time_s in expected:
                self.assertAlmostEqual(s.attitude,expected.pop(s.time_s),delta=.0005)
            if s.time_s>=50:
                tail.append(s.attitude)
        self.assertFalse(expected)
        self.assertAlmostEqual(min(tail),.97946,delta=.0001)
        self.assertAlmostEqual(max(tail),1.02054,delta=.0001)

    def test_grid_and_time_constants(self):
        for dt in (0, -.1, .003, float('nan')):
            with self.assertRaises(ValueError):
                next(simulate(dt=dt))
        with self.assertRaises(ValueError):
            Parameters(rocket_tau=0)


if __name__ == '__main__':
    unittest.main()
