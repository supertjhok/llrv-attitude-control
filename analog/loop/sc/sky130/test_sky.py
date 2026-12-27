"""Regressions on the saved circuit results, with no external data needed."""
import unittest
from pair import pair,selected,PDK,ROOT,SCALE,size,np,csv
from projection import data,late_fit

class Check(unittest.TestCase):
    def test_pair(self):
        for s in [200,500]:
            body='\n'.join(pair(**selected(s),cycles=256)).replace(str(PDK),'sky130A')
            self.assertEqual(body,(ROOT/f'pitch_{s}.cir').read_text())
            self.assertEqual(body.count('sky130_fd_pr__cap_mim_m3_1'),8)
            self.assertEqual(body.count('Xtail '),2)
    def test_bank(self):
        caps=data('caps.csv')
        self.assertAlmostEqual(caps['bank']['C_fF']/caps['unit']['C_fF'],2000)
        self.assertAlmostEqual(caps['unit']['C_fF'],size(4))
    def test_offset(self):
        p=data('probes.csv')
        self.assertEqual(len(p),134)
        for s in (200,500):
            err=lambda k:abs(p[k+'_offset']['increment']-p[k+'_zero']['increment'])
            self.assertGreater(err(f'normal_{s}')/err(f'q_read{s}'),60)
            self.assertTrue(np.all(np.isfinite(late_fit(s,'y'))))
    def test_cascade(self):
        with (ROOT/'extended.csv').open() as f:r=list(csv.DictReader(f))
        self.assertEqual(len(r),512)
        for x in r[255::256]:
            self.assertLess(abs(float(x['q'])/.128-1),.00003)
            self.assertLess(abs(float(x['y'])/.008224-1),.0002)
    def test_cmfb(self):
        t,a,b=np.loadtxt(ROOT/'common_mode.csv',delimiter=',',skiprows=1).T
        self.assertLess(abs(np.interp(2.74,t,b)-.9),.001)
        self.assertGreater(abs(np.interp(2.74,t,a)-.9),.05)
    def test_events(self):
        with (ROOT/'summary.csv').open() as f:r=list(csv.DictReader(f))
        for s in ('200','500'):
            group={x['case']:x for x in r if x['S']==s}
            self.assertEqual(int(group['fixed_trim']['min_count']),230)
            self.assertEqual(int(group['fixed_trim']['max_unmatched']),0)
            self.assertTrue(float(group['thermal']['opening_us'])>float(group['fixed_trim']['opening_us']))
if __name__=='__main__':unittest.main()
