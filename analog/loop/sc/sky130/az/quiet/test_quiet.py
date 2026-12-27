import unittest
from timegrid import *

class Adjoint(unittest.TestCase):
    def test_periodic_forward(self):
        # Scalar periodic RC plus an independent grounded reference.
        # Solve every positive and negative origin explicitly.
        p=40
        t=np.arange(p)/p
        g=1+.35*np.sin(2*np.pi*t)
        c=(1+.25*np.cos(4*np.pi*t))/(3*F)
        gain=1+.4*np.cos(2*np.pi*t)
        f=F*.213
        case=dict(g=np.array([g,np.ones(p)]),c=np.array([c,np.zeros(p)]),
            nodes=['op','om'],ix=np.array([[0,1],[0,1]]),src=np.array([0,0]),
            dst=np.array([2,2]),dens=np.tile(gain[:,None]**2,(1,2)),ef=np.array([0.,1.]))
        for order in (1,2):
            psd,err=solve(case,np.array([f]),order=order)
            self.assertLess(err,1e-10)
            delay=np.roll(np.eye(p,dtype=complex),1,axis=0)
            delay[0,-1]=np.exp(-2j*np.pi*f/F)
            d=np.eye(p)-delay
            if order==2:d+=.5*d@d
            lhs=np.diag(g)+F*p*d@np.diag(c)
            bands=f+np.fft.fftfreq(p)*p*F
            drive=np.exp(2j*np.pi*np.outer(t,bands/F))*gain[:,None]
            out=np.linalg.solve(lhs,drive)[36]
            np.testing.assert_allclose(psd[:,0],[sum(abs(out)**2),sum(abs(out)**2/abs(bands))],rtol=1e-10)
    def test_saved_budget(self):
        def read(name):
            with (ROOT/name).open() as f:return list(csv.DictReader(f))
        budget=read('budget.csv')
        convergence=read('convergence.csv')
        for tag in ('base5120','opt5120'):
            for method in ('bdf2_16','full'):
                a=[r for r in budget if r['case']==tag and r['method']==method]
                self.assertAlmostEqual(sum(float(r['share']) for r in a),100)
                total=next(float(r['rms_uV']) for r in convergence if r['case']==tag and r['method']==method)
                self.assertAlmostEqual(sum(float(r['rms_uV'])**2 for r in a),total**2)
        self.assertEqual(len(read('pitch_runs.csv')),224)
        for r in read('pitch_runs.csv'):
            self.assertEqual((r['count'],r['miss'],r['extra']),('230','0','0'))
        self.assertEqual(len(read('transient.csv')),256)
    def test_decks(self):
        from verify400 import pair,FINAL
        for name,deck in [('pitch',pair()),('noise',lines(FINAL))]:
            expected='\n'.join(deck).replace(str(PDK)+'/libs.tech','sky130A/libs.tech')
            self.assertEqual((ROOT/(name+'.cir')).read_text(),expected)
        self.assertEqual(len(list((ROOT/'chain.csv').read_text().splitlines())),49)

    @unittest.skipUnless((ROOT/'runs/native/native.npz').exists(),'requires native analysis cache')
    def test_previous_native(self):
        with (ROOT.parent/'refined.csv').open() as f:
            data=[float(r['V2_Hz']) for r in csv.DictReader(f) if int(r['S'])==200 and int(r['M'])==26]
        x=np.load(ROOT/'runs/native/native.npz')
        np.testing.assert_allclose(x['psd'].sum(axis=0),data,rtol=1e-7)
    @unittest.skipUnless((ROOT/'runs/dump/orbit.npz').exists(),'requires sampled orbit')
    def test_individual_sources(self):
        x=np.load(ROOT/'runs/dump/native.npz')
        a=np.load(ROOT/'runs/dump/orbit.npz')
        lookup=dict(zip(x['names'],x['psd'][:,0]))
        np.testing.assert_allclose(a['check'],[lookup.get(k,0) for k in a['names']],rtol=1e-6,atol=1e-26)
