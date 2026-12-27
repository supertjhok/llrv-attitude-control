from scipy.integrate import trapezoid
import unittest
from chain import cascade
from periodic import periodic
from tune import selected
from pitch import *
from study import solve

class TestAZ(unittest.TestCase):
    def test_wiring(self):
        for s in (200,500):
            kw=selected(s)
            a,_=build(**kw)
            self.assertIn('Rroutep fbp op 5',a)
            self.assertIn('Verr gate gp 0',a)
            self.assertFalse(any(l.startswith('Xswfb') for l in a))
            self.assertEqual(len([l for l in a if l.startswith('Xcapinj')]),2)
            kw.pop('seedcm')
            for name,deck in [('pitch',cascade(s)),('noise',periodic(m=26,pts=1024,steps=4,**kw))]:
                body='\n'.join(deck).replace(str(PDK)+'/libs.tech','sky130A/libs.tech')
                self.assertEqual(body,(HERE/f'{name}_{s}.cir').read_text())

    def test_noise(self):
        for s in (200,500):
            for mode in ['old','tuned']:
                f,p=spectrum(s,mode,26)
                self.assertEqual(len(f),17)
                area=trapezoid(p,f)
                draws=synth(s,mode,26,212)
                np.testing.assert_allclose(np.mean(draws**2,axis=0),area,rtol=.2)
                self.assertLess(abs(np.corrcoef(draws.T)[0,1]),.15)
            for file in ['refined.csv','noise.csv','spot.csv']:
                for r in rows(file,s):
                    self.assertLessEqual(float(r['residual']),1)
                    self.assertGreater(float(r['V2_Hz']),0)
            for m in (16,26):
                a=[r for r in rows('refined.csv',s) if int(r['M'])==m]
                f,p=spectrum(s,'tuned',m)
                self.assertAlmostEqual(np.sqrt(trapezoid(p,f))*.36e6,float(a[-1]['cumulative_uV']),places=5)

    def test_sample_feedback(self):
        n=200
        x=np.zeros((102*n,2))
        x[0]=.01,-.02
        opts=dict(memory=np.zeros(6),ramp=True)
        with self.assertRaises(ValueError):solve(n,samples=x[:-1],**opts)
        _,y=solve(n,samples=x,**opts)
        np.testing.assert_allclose(y[:2,:2],[[-.02,.01],[.01/n,0]])
        self.assertAlmostEqual(y[2,0],.01/n)

    def test_results(self):
        for s in (200,500):
            chain=rows('chain.csv',s)
            for k,ref in [('rate','ideal_q'),('angle','ideal_y')]:
                self.assertLess(abs(float(chain[-1][k])/float(chain[-1][ref])-1),.01)
            for r in rows('tuned.csv',s):
                self.assertLess(abs(float(r['late_ppm'])),.4)
            self.assertEqual(len(rows('ensemble.csv',s)),248)
            self.assertEqual(len(rows('wide.csv',s)),128)

if __name__=='__main__':unittest.main()
