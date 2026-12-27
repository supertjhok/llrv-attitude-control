"""Integrity and regression checks for the local revision 4 study."""
import unittest
from export4 import D, decks, portable, read, np
from budget4 import classify, simpson

class Revision4(unittest.TestCase):
    def test_decks(self):
        for name,lines in decks().items():
            self.assertEqual((D/name).read_text(),portable(lines))
        a=(D/'cell4.cir').read_text()
        self.assertEqual(a.count('__res_xhigh_po_0p35'),42)
        self.assertEqual(a.count('Xrdshunt'),2)
        self.assertEqual(a.count('Xflush'),4)
        self.assertEqual(a.count('Xclearsense'),4)
        self.assertIn('{(4-.25)*T}',a)
        self.assertIn('{(4+.06)*T}',a)
        pulses=[s for s in a.splitlines() if 'PULSE(' in s]
        self.assertEqual(len(pulses),7)
        self.assertTrue(all('{4*T+' in s for s in pulses))
        self.assertEqual((D/'rev4.cir').read_text().count('Vprecharge '),2)

    def test_power(self):
        rows=read(D/'transfer.csv')
        self.assertEqual(len(rows),26)
        for r in rows:
            self.assertLess(float(r['new_uW']),.4*float(r['old_uW']))
        carry=[float(x['new_uV']) for x in rows if x['corner']=='tt_mm']
        self.assertTrue(all(np.diff(carry)[::2]>0))
        runs=read(D/'production.csv')
        self.assertEqual(len(runs),5)
        self.assertTrue(all(r['status']=='ok' and float(r['pre_ppm'])<100 for r in runs))
        self.assertLess(float(runs[0]['power_uW']),185)

    def test_reset_and_trim(self):
        rows=read(D/'equal.csv')
        self.assertEqual(len(rows),4)
        self.assertLess(np.ptp([float(r['first_uV']) for r in rows]),.01)
        r=read(D/'eq_trimmed.csv')[0]
        self.assertEqual((r['dac'],r['bank']),('687','141'))
        self.assertLess(abs(float(r['zero_uV'])),.005)
        self.assertLess(abs(float(r['hold_uV'])),.005)
        pair=read(D/'pair.csv')
        self.assertEqual(len(pair),2)
        self.assertAlmostEqual(float(pair[-1]['rate']),.001,delta=5e-6)
        self.assertTrue(0<float(pair[0]['angle'])<float(pair[1]['angle']))

    def test_spectra(self):
        rows=read(D/'bands.csv')
        for case in ['ref','clock','settled','final']:
            for p in (2560,5120,10240):
                b={r['source']:r for r in rows if r['case']==case and int(r['phases'])==p}
                self.assertEqual(len(b),9)
                self.assertLessEqual(float(b['total']['pss']),1)
                self.assertLess(float(b['total']['closure']),1e-6)
                with np.load(D/f'{case}{p}.npz') as z:
                    x,f=z['psd'],z['hz']
                    self.assertTrue(np.all(np.isfinite(x)&(x>=0)))
                    np.testing.assert_array_equal(z['group'],[classify(n) for n in z['names']])
                    power=simpson(x.sum(axis=0)*f,x=np.log(f))*1e12
                    self.assertAlmostEqual(power,float(b['total']['full_uV'])**2,places=6)
                for band in ['low_uV','upper_uV','full_uV']:
                    v={s:float(r[band])**2 for s,r in b.items()}
                    self.assertAlmostEqual(v['total'],v['core']+v['added'],places=6)
                    self.assertAlmostEqual(v['calibration'],v['DAC']+v['bank']+v['registers'],places=6)
                if case in ('settled','final'):
                    self.assertTrue(5<float(b['calibration']['full_uV'])<6)
                if case=='final':
                    self.assertTrue(0<float(b['precharge']['full_uV'])<.1)
