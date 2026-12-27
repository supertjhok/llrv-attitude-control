"""Run with python -m unittest test_sc in this directory."""
import unittest
from circuit import circuit,raw,HERE,RUN,np,csv,sample
from study import solve,assess,reference
from spread import thermal,caps,scale

class Checks(unittest.TestCase):
    def test_decks(self):
        for s in [200,500]:
            expected=circuit(amp='828',N=2000,S=s,read='ramp',offset=.99,
                             local=True,compact=True,stop=1.02,rel='3e-5')
            self.assertEqual((HERE/f'ramp_2000_{s}.cir').read_text(),expected)
            self.assertEqual(expected.count(' OPAx828\n'),4)
            self.assertIn('Brecq rate',expected)
            self.assertIn('Brecy attitude',expected)
        self.assertNotIn('.include',circuit(amp='ideal'))

    def test_capacitors(self):
        for n in [250,1000,2000]:
            cs,cf=caps(n)
            np.testing.assert_allclose(cs/cf*scale*[.8,2],np.ones(2)/n,rtol=1e-13)
        self.assertAlmostEqual(thermal(1000)['nq']/thermal(4000)['nq'],2.)

    def test_opening_and_packets(self):
        for shift in [0,.78]:
            n=1000
            edges,x=solve(n,shift=shift,lead=0)
            first=1.14-.04*np.log(.9)
            self.assertAlmostEqual(edges[0,0],first,places=12)
            i=np.arange(1350)
            u=np.maximum(0,1-np.exp(-(np.maximum((i+.5-shift)/n-first,0))/.05))
            q=u.cumsum()/n
            y=np.r_[0,q[:-1].cumsum()/n]
            np.testing.assert_allclose(x[:len(i),0],y,atol=1e-14)
            np.testing.assert_allclose(x[:len(i),1],q,atol=1e-14)
            _,r=solve(n,ramp=True,shift=shift)
            np.testing.assert_allclose(r[:len(i),1]+.2/n*r[:len(i),3],q,atol=1e-14)

    def test_reconstruction(self):
        ramp=assess(2000,ramp=True)
        self.assertEqual((ramp['openings'],ramp['miss'],ramp['extra']),(230,0,0))
        self.assertLess(ramp['open_ms'],.015)
        self.assertAlmostEqual(assess(1000)['late_period_ms'],430.,places=6)
        self.assertLess(abs(reference()[0][-1,0]-99.9515238),2e-7)

    def test_spice_evidence(self):
        with (HERE/'check.csv').open() as f: rows=list(csv.DictReader(f))
        for deck in ['ramp_2000_200','ramp_2000_500']:
            err=[abs(float(r['difference_us'])) for r in rows if r['deck']==deck]
            self.assertEqual(len(err),3)
            self.assertLess(max(err),17)
        with (HERE/'bipolar.csv').open() as f: d={r['case']:r for r in csv.DictReader(f)}
        self.assertAlmostEqual(float(d['stray828']['rate_gain_ppm'])-float(d['828_200000']['rate_gain_ppm']),20000,delta=2)
        self.assertGreater(abs(float(d['828_5000000']['rate_gain_ppm'])),500)

    @unittest.skipUnless((RUN/'ideal_200000.raw').exists(),'optional LTspice cache')
    def test_charge(self):
        q,y=sample(RUN/'ideal_200000.raw',200,1000,32)
        i=np.arange(1,33)
        np.testing.assert_allclose(q,i*1e-3,atol=2e-7)
        np.testing.assert_allclose(y,i*(i+1)*.5e-6,atol=2e-8)

if __name__=='__main__':
    unittest.main()
