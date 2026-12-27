import unittest
from trim import program
from decks import *

class Revision3(unittest.TestCase):
    def test_devices(self):
        a=experiment(flip=True)
        self.assertEqual(sum(l.startswith('Xload') for l in a),44)
        self.assertEqual(sum(l.startswith('Xsel') for l in a),36)
        self.assertFalse(any(l.startswith(('Vback','Xcapload')) for l in a))
        for side in 'pm':
            self.assertEqual(sum(int(l.split('mf=')[1]) for l in a if l.startswith('Xcapseg'+side)),511)
        for phase in phases:
            self.assertTrue(any(l.startswith(f'Rclkp{phase} pout{phase} {phase} ') for l in a))
            self.assertTrue(any(l.startswith(f'Rclkn{phase} nout{phase} {phase}i ') for l in a))
        for k in range(-511,512):
            b=Code(k).bits()
            self.assertEqual(sum(b[f'b{i}']<<i for i in range(9)),abs(k))
            self.assertEqual(sum(b[t] for t in ('straight','crossed','park')),1)

    def test_export(self):
        for name,a in [('rev3',cascade()),('cell3',experiment(flip=True)),
                       ('rev3b',cascade(physical=True)),('cell3b',experiment(flip=True,linear=False,fastbank=True))]:
            text=(HERE/(name+'.cir')).read_text()
            self.assertEqual(text,('\n'.join(a)+'\n').replace(str(PDK)+'/libs.tech','sky130A/libs.tech'))
            if name.endswith('b'):
                n=2 if name.startswith('rev') else 1
                self.assertEqual(text.count('sky130_fd_pr__res_high_po_0p35'),54*n)
                self.assertEqual(sum(l.startswith('Xsel') and 'pfet_01v8_lvt' in l for l in a),18*n)

    def test_register_bank(self):
        rows=read('registers.csv')
        self.assertEqual(len(rows),3)
        for r in rows:
            self.assertAlmostEqual(float(r['polarity']),np.sign(int(r['bank'])),places=4)
            self.assertLess(float(r['worst_pin_error_mV']),5)
        sized=[r for r in read('selectors.csv') if r['p_lvt']=='sized']
        self.assertEqual(len(sized),5)
        self.assertLess(max(float(r['settle_1pct_ns']) for r in sized),350)

    def test_dac(self):
        rows=read('dac.csv')
        self.assertEqual(len(rows),7*1024)
        self.assertTrue(all(abs(float(r['dnl']))<.11 for r in rows))
        spots=read('spot.csv')
        self.assertEqual(len(spots),24)
        self.assertTrue(all(r['status']=='ok' for r in spots))
        # A real mismatch reversal must survive any sorting for the plot.
        mm=[float(r['uV']) for r in spots if r['seed']=='302' and r['code'] in ('511','512')]
        self.assertGreater(mm[0],mm[1])
        for r in read('remap.csv'):
            self.assertLessEqual(abs(float(r['selected_error_uV'])),abs(float(r['initial_error_uV'])))

    def test_measurements(self):
        for file,n in [('macro.csv',6),('sized.csv',4),('ablation.csv',2)]:
            a=read(file)
            self.assertEqual(len(a),n)
            for r in a:
                self.assertEqual(r['status'],'ok')
                self.assertLess(float(r['pre_ppm']),100)
                self.assertLess(float(r['restore_ns']),450)
                self.assertGreater(min(float(r[k]) for k in ('track_gap_ns','az_gap_ns','packet_gap_ns')),29)
        chain=read('cascade.csv')
        self.assertEqual(len(chain),8)
        self.assertAlmostEqual(float(chain[-1]['rate']),.004,delta=3e-6)
        self.assertAlmostEqual(float(chain[-1]['angle']),9e-6,delta=1e-7)

    def test_physical(self):
        rows=read('physical.csv')
        self.assertEqual(len(rows),4)
        for r in rows:
            if r['status']!='ok':
                self.assertEqual((r['corner'],r['par']),('ss','base'))
                continue
            self.assertLess(float(r['pre_ppm']),100)
            self.assertLess(float(r['restore_ns']),450)
        for r in read('cold.csv'):
            self.assertEqual(r['status'],'ok')
            self.assertLess(float(r['pre_ppm']),100)
        mm=read('loaded.csv')
        self.assertEqual([r['seed'] for r in mm],['301','302'])
        for r in mm:
            options=read('lookup'+r['seed']+'.csv')
            best=min(options,key=lambda k:abs(float(k['uV'])-float(k['target'])))
            self.assertEqual(r['dac'],best['code'])
            self.assertAlmostEqual(1000*float(r['after_back_mV']),float(best['uV']),delta=.2)
            self.assertLess(abs(float(r['after_hold_uV'])),.015)
            self.assertLess(abs(float(r['after_drift_ppm'])),.04)

    def test_train_and_replay(self):
        ref=read('baseline.csv')
        a=read('calibration.csv')
        self.assertEqual(len(a),4)
        table=np.array([float(r['uV']) for r in read('dac.csv') if r['corner']=='tt'])
        for x,r in zip(ref,a,strict=True):
            self.assertEqual(r['status'],'ok')
            self.assertEqual(x['cs_fF'],r['cs_fF'])
            train=read('check'+r['seed']+'.csv')[0]
            self.assertEqual(program(train,table),Code(int(r['bank']),int(r['dac'])))
            self.assertLess(abs(float(r['after_hold_uV'])),.012)
            self.assertLess(abs(float(r['after_drift_ppm'])),.03)
