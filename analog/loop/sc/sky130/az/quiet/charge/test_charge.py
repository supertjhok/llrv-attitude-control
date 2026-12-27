from results import *
from cascade import pair
import unittest

class CheckCharge(unittest.TestCase):
    def test_capacitors(self):
        for k,d in designs.items():
            self.assertAlmostEqual(d.cf/size(d.unit),2000)
            eff=size(d.tap)**2/(d.mid+2*size(d.tap))
            self.assertAlmostEqual(eff/d.cf*1e6,d.trim)
            self.assertAlmostEqual(size(d.width),d.mid)
            self.assertGreater(d.mid,0)
    def test_decks(self):
        for k in ('shortR','mixR','bank6R'):
            body='\n'.join(pair(designs[k])).replace(str(PDK)+'/libs.tech','sky130A/libs.tech')
            self.assertEqual((HERE/(k+'.cir')).read_text(),body)
            self.assertEqual(body.count('Xcapload'),4)
            self.assertEqual(body.count('Xinp '),2)
            self.assertNotIn('Iseed ',body)
    def test_noise_and_area(self):
        table={r['name']:r for r in rows('designs.csv')}
        for k,r in table.items():
            a=[part for part in rows('sources.csv') if part['name']==k]
            for y in ('LF_uV','upper_uV','total_uV'):
                self.assertAlmostEqual(sum(float(g[y])**2 for g in a),float(r[y])**2)
            self.assertAlmostEqual(float(r['total_uV'])**2,float(r['upper_uV'])**2+float(r['LF_uV'])**2)
        self.assertLess(float(table['shortR']['area_mm2']),base.area)
        self.assertLess(float(table['mixR']['LF_uV']),float(table['ref']['LF_uV'])/2)
    def test_settling(self):
        a=[r for r in rows('settling.csv') if r['kind']=='pre' and r['fine']=='2000']
        self.assertEqual(len(a),5)
        for r in a:
            if r['name']=='ref':
                self.assertTrue(np.isnan(float(r['restore_ns'])))
            else:
                self.assertLess(float(r['restore_ns']),375)
                self.assertLess(abs(float(r['pre_error_ppm_FS'])),100)
        self.assertEqual(len(rows('chain.csv')),144)
    def test_fork(self):
        a=rows('fork_check.csv')
        self.assertEqual(len(a),6)
        self.assertLess(max(float(r['fraction_l1']) for r in a),1e-9)
    def test_pitch(self):
        a=rows('draws.csv')
        self.assertEqual(len(a),504)
        for r in a:
            self.assertEqual((r['count'],r['miss'],r['extra']),('230','0','0'))
