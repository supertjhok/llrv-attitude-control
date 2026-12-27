"""Run in analog/ with python -m unittest -v test_performance."""
import unittest

import numpy as np
from scipy.integrate import solve_ivp, simpson

from performance import (covariance, evaluate, system, stages, IDEAL, DRIVE, LIMIT,
                         PARTS, best)


class PitchTests(unittest.TestCase):
    def test_white_double_integrator(self):
        # One-sided unit PSD at the input, y''=u. Integral of (T-t)^2 / 2.
        for t in (.0004, .2, 4, 40):
            a = np.array([[0., 0.], [1., 0.]])
            f, p = covariance(a, np.eye(2), np.array([[1., 0.]]), t)
            np.testing.assert_allclose(f, [[1,0],[t,1]], atol=1e-13)
            np.testing.assert_allclose(p[0], [[t/2,t*t/4],[t*t/4,t**3/6]], rtol=1e-12)

    def test_thermal_equilibrium(self):
        # Integrated Johnson noise across a shunt capacitor must approach kT/C.
        from performance import KT
        r, c = 2e4, 1e-7
        _, p = covariance(np.array([[-1/(r*c)]]), np.array([[1/c]]),
                          np.array([[4*KT/r]]), 30*r*c)
        np.testing.assert_allclose(p[0,0,0], KT/c, rtol=1e-10)

    def test_independent_impulse_quadrature(self):
        # Compute output impulse weights backwards from the measurement.
        for s, c in [(20,1e-6),(200,1e-7)]:
            a,b,white,*_ = system(stages(s,c,'OPA189','OPA189',1e4),100*s)
            t = (4+1/(2*np.pi*100))/s
            grid = np.r_[0.,np.geomspace(1e-13,t,10001)]
            sol = solve_ivp(lambda _, y: a.T@y, (0,t), np.eye(9)[-1], jac=a.T,
                            method='Radau', rtol=1e-10, atol=1e-16, t_eval=grid)
            self.assertTrue(sol.success)
            weights = (sol.y.T@b)**2 @ white.T/2
            independent = simpson(weights, x=grid, axis=0)
            _, p = covariance(a,b,white,t)
            np.testing.assert_allclose(p[:,-1,-1], independent, rtol=2e-6)

    def test_flicker_convergence(self):
        for s,c,name in [(1,1e-6,'OPA140'),(200,1e-7,'OPA189'),(10000,1e-9,'OPA828')]:
            base = evaluate(s,c,name,name)
            fine = evaluate(s,c,name,name,points=16000)
            self.assertLess(abs(base['rms_uV']/fine['rms_uV']-1),.005)

    def test_screen_and_time(self):
        self.assertAlmostEqual(IDEAL,7.1625)
        rows = [evaluate(200,1e-7,x,x) for x in PARTS]
        r = best(rows, 'bits')[0]
        self.assertEqual(r['summer'],'OPA189')
        self.assertTrue(12 < r['bits'] < 13)
        self.assertTrue(DRIVE < r['max_input_V'] < LIMIT)
        self.assertAlmostEqual(r['solve_s'],.02)
        self.assertLess(r['max_output_V'],LIMIT)
        self.assertLess(evaluate(200,1e-7,'OPA189','OPA189',ppm=1000)['bits'],8)
        fast = evaluate(1e5,1e-10,'OPA828','OPA828')
        self.assertFalse(fast['passes'])
        self.assertEqual(best([fast], 'bits'),[])


if __name__ == '__main__':
    unittest.main()
