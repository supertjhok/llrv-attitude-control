"""Portable regression tests. The batch sweeps additionally verify raw waveforms."""
import csv
import unittest
from bridge import deck,HERE,np
from chain import cases,SELECTED
from study import solve,assess
from system_study import table,aperture,fit

class Check(unittest.TestCase):
    def test_pairs(self):
        br=table('bridge')
        for v in ['q_ppm','y_ppm']:
            self.assertLess(abs(br['fine'][v]-br['fine_no_C'][v]),10)
            self.assertLess(abs(br['nominal'][v]-br['no_board_C'][v]),10)
            self.assertGreater(br['fine_signal_first'][v],10000)
        self.assertGreater(abs(br['dummy50']['q_offset_ppm']),abs(br['mismatch']['q_offset_ppm']))

    def test_selected(self):
        chain=table('chain')
        for speed,key in SELECTED.items():
            name=key+'_band'+str(speed)
            body=deck(local=True,**dict(cases())[name])
            self.assertEqual(body,(HERE/f'bench_{speed}.cir').read_text())
            self.assertEqual(body.count(' OPAx828\n'),8)
            self.assertNotIn('Vsaw',body)
            self.assertEqual(body.count('Mcomp'),8)
            self.assertLess(chain[name]['y_pk_uV'],chain[name]['direct_y_pk_uV']/50)
            self.assertLess(abs(chain[key+'_fine'+str(speed)]['q_mean_uV']-chain[key+str(speed)]['q_mean_uV']),.02)
            r=assess(2000,**fit(chain,key,speed))
            self.assertEqual((r['miss'],r['extra'],r['openings']),(0,0,230))

    def test_aperture(self):
        for end in [1.005,1.03]:
            a,b,origin,g,*_=aperture(.90,end,.00023)
            x=np.linspace(a,a+1,100000,endpoint=False)+.5e-5
            err=np.where(x<b,0,origin+g*(x-b))-(x-1)
            self.assertAlmostEqual(np.mean(err),.00023,places=10)

    def test_instantaneous_limit(self):
        # A vanishingly short track and no pedestal reproduces generation one.
        e,_=solve(1000,ramp=True)
        p,_=solve(1000,pump=(.8,.8+1e-10,-.2,1,0,0))
        np.testing.assert_allclose(p[:460],e[:460],rtol=0,atol=1e-8)

    def test_trials(self):
        for path in ['timing','noise']:
            with (HERE/(path+'.csv')).open() as f:
                rows=list(csv.DictReader(f))
            self.assertGreaterEqual(len(rows),192)
            self.assertTrue(all(np.isfinite(float(r['rms_us'])) for r in rows))
            self.assertTrue(all(int(r['count'])==230 for r in rows))
if __name__=='__main__':unittest.main()
