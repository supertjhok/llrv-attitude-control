import unittest
from calibrate import *

class Revision(unittest.TestCase):
    def test_devices(self):
        for name,a in [('rev2.cir',pair_deck()),('noise.cir',native())]:
            self.assertEqual((ROOT/name).read_text(),'\n'.join(a).replace(str(PDK)+'/libs.tech','sky130A/libs.tech'))
            for line in a:
                self.assertEqual(line.count('('),line.count(')'))
                if line.startswith(('Xswdis','Xswref','Xswsum','Xswsig','Xlink','Xfix','Xautoz','Xnull','Xsense','Xret')):
                    self.assertEqual('_lvt' in line,line.split()[0][-1]=='n')
                if line.startswith('Xswdis'):self.assertEqual(line.split()[3],'back'+line.split()[0][-2])
        self.assertEqual(sum('m=2000 mf=2000' in l for l in pair_deck()),4)
        self.assertEqual(sum('m=146 mf=146' in l for l in pair_deck()),4)

    def test_signed_trim(self):
        for code,node in [(146,'tapp'),(-146,'tapm'),(0,'vc')]:
            a=pair_deck(replace(final,bank=code))
            self.assertEqual(next(l.split()[1] for l in a if l.startswith('Xcappickp')),node)
            self.assertEqual(pick(coupling(code)),code)
        self.assertAlmostEqual(coupling(146),.89606,places=5)

    def test_hot_and_cold(self):
        a=read('corners.csv')
        self.assertEqual(len(a),94)
        self.assertTrue(all(r['status']=='ok' and float(r['pre_ppm'])<100 and float(r['restore_ns'])<450 for r in a))
        self.assertEqual(len(set((r['corner'],r['V'],r['C'],r['par']) for r in a)),94)
        for r in a:
            if r['corner']=='ss' and r['C']=='-40' and r['V']=='1.62':
                self.assertLess(abs(float(r['gain_ppm'])),300)
        for r in read('steps.csv'):
            if r['relaxed']=='sparse':
                self.assertEqual(r['status'],'ok')
                self.assertLess(float(r['pre_ppm']),65)
        self.assertTrue(all(r['status']=='ok' for r in read('controls.csv')))

    def test_chain(self):
        a=read('chain.csv')
        self.assertEqual(len(a),192)
        for r in a[47::48]:
            self.assertLess(abs(float(r['rate'])/.024-1),.002)
            self.assertLess(abs(float(r['angle'])/.000294-1),.01)

    def test_trims(self):
        a=read('draws.csv')
        self.assertEqual(len(set(r['seed'] for r in a)),64)
        self.assertTrue(all(r['status']=='ok' and float(r['pre_ppm'])<100 for r in a))
        b=read('calibration.csv')
        self.assertEqual(len(b),34)
        self.assertTrue(all(r['status']=='ok/ok' for r in b))
        def rms(key):return np.sqrt(np.mean([float(r[key])**2 for r in b[:24]]))
        self.assertLess(rms('after_hold_uV'),rms('before_hold_uV')/100)
        self.assertLess(rms('scaled_gain_ppm'),35)
        self.assertLess(rms('after_drift_ppm'),rms('before_drift_ppm'))

    def test_noise(self):
        a=read('noise.csv')+read('resolve.csv')
        totals=[r for r in a if r['source']=='total']
        self.assertEqual(len(totals),6)
        for r in totals:
            self.assertLess(float(r['pss']),1)
            self.assertLess(float(r['closure']),1e-5)
            cols=[v for v in a if (v['name'],v['phases'])==(r['name'],r['phases']) and v['source']!='total']
            for k in ('low_uV','upper_uV','full_uV'):
                self.assertAlmostEqual(sum(float(v[k])**2 for v in cols),float(r[k])**2)
        self.assertEqual(len(read('native.csv')),11)

if __name__=='__main__':unittest.main()
