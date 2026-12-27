"""Offline checks on stored results and a direct coupled linear solve."""
import unittest
from statistics400 import *
from joint import spectra
from devices import convert, joint

class Qualification(unittest.TestCase):
    def test_full_circuit(self):
        for deck,name in [(convert(pair(cfg)),'balanced_mim.cir'),(joint(5120),'joint.cir')]:
            text='\n'.join(deck).replace(str(PDK)+'/libs.tech','sky130A/libs.tech')
            self.assertEqual(text,(D/name).read_text())
            self.assertEqual(text.count(' m=2000 mf=2000'),4)
            self.assertEqual(text.count('sky130_fd_pr__cap_mim_m3_1'),32)
            self.assertTrue(all(l.startswith(('Cbottom','Cpar')) for l in text.splitlines() if l.startswith('C')))

    def test_common_noise_against_forward(self):
        # Solve the full time grid forward with independent, phase-local sources.
        # Two unidirectionally coupled RC states, time-varying C and transfer.
        p,n=10,4
        f=77000.
        w=np.exp(2j*np.pi*f/F)
        g=np.tile(np.eye(n),(p,1,1))
        g[:,2,0]=np.linspace(-.2,-.6,p)
        c=g*0+np.eye(n)[None]*np.linspace(.8,2,p)[:,None,None]
        a=np.zeros((p,n,p,n),complex)
        for j in range(p):
            a[j,:,j,:]+=g[j]
            for h,v in enumerate((1.5,-2,.5)):
                a[j,:,j-h,:]+=v*c[j-h]*w**((j-h)//p)
        x=np.linalg.inv(a.reshape(p*n,p*n)).reshape(p,n,p,n)
        forward=np.stack((x[9,0]-x[9,1],w*(x[0,0]-x[0,1]),w*(x[4,2]-x[4,3])))
        d=dict(g=g.reshape(p,-1).T,c=c.reshape(p,-1).T/(F*p),ix=np.indices((n,n)).reshape(2,-1),
               nodes=['qp','qm','yp','ym'],names=['r.xq.a','r.xy.b'],ef=np.zeros(2),
               src=np.array([0,2]),dst=np.array([4,4]),dens=np.ones((p,2)))
        _,S,_=next(spectra(d,np.array([f])))
        for i in range(2):
            y=forward[:,:,2*i]
            np.testing.assert_allclose(S[i],p*y@y.T.conj(),rtol=1e-10,atol=1e-12)

    def test_noise(self):
        for p in (1280,2560,5120):
            a=read('joint'+str(p))
            self.assertLess(max(a['residual']),1e-8)
            for col in ['r','a','y','ra_re','ra_im','ry_re','ry_im','ay_re','ay_im']:
                np.testing.assert_allclose(a['sum_'+col],a['q_'+col]+a['y_'+col],atol=0)
            for x in ('ra','ry','ay'):self.assertTrue(np.all(coherence(a,x)<=1+1e-10))
        b=integrate(a)
        self.assertGreater(b[0]['rho_ra'],.999)
        self.assertGreater(coherence(a,'ry')[0],.99)
        self.assertLess(abs(b[-1]['rho_ry']),.001)
        self.assertLess(b[-1]['rate_from_angle_uV'],2)

    def test_condition_coverage(self):
        a=read('pvt')[:45]
        self.assertEqual(len(set(zip(a['corner'],a['V'],a['C']))),45)
        self.assertTrue(np.all(a['status']=='ok'))
        self.assertEqual(sum(a['pre_ppm']>100),16)
        self.assertLess(max(read('advance')['pre_ppm'][:15]),100)
        b=read('retry')
        self.assertTrue(np.all(b['status']=='ok'))
        self.assertLess(max(abs(b['pre_ppm'][::2]-b['pre_ppm'][1::2])),.1)

    def test_draws(self):
        a=read('mismatch')
        self.assertEqual(len(np.unique(a['seed'])),64)
        self.assertTrue(np.all(a['status']=='ok'))
        self.assertGreater(np.corrcoef(a['csp_fF']+a['csm_fF'],a['gain_ppm'])[0,1],.99)
        self.assertAlmostEqual(np.mean(a['cf_pF']),106.5645,delta=.02)
        self.assertAlmostEqual(np.std(a['cf_pF'])/106.5645,.028/(4.975*np.sqrt(2000)),delta=.00004)

    def test_acceleration(self):
        a=read('speed')
        self.assertEqual(len(a),12)
        for x in ('PSD','rms'):np.testing.assert_allclose(a[x],a['fast_'+x],rtol=1e-9,atol=0)

if __name__=='__main__':unittest.main()
