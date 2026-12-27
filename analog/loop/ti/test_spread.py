"""Regression checks using released result tables and the local nonlinear kernel."""
import unittest
from xml.etree import ElementTree
from var_spice import table, TUNED, np, mean_board
from schematic import schematic,deck
from propagate import replay, groups, delta, jacobian, DEG
from loop import Circuit, compile_kernel

class SpreadChecks(unittest.TestCase):
    def test_kernel(self):
        ref=Circuit(compile_kernel(),seconds=102).run()
        y,t=replay(2000)
        np.testing.assert_allclose(y,ref.trajectory[:20001,:2]*DEG,atol=2e-9)
        np.testing.assert_allclose(t,ref.events[:460],atol=2e-10)
        force=np.zeros((204000,9))
        force[39,2]=1e-4
        y,_=replay(2000,force)
        self.assertAlmostEqual(y[4,1],DEG*1e-4)
        self.assertEqual(y[3,1],0)

    def test_analytic_leads(self):
        for r in table('component_slopes.csv'):
            if r['part']!='Ci10':continue
            expected=-40 if int(r['S'])<=10 else -6.64
            self.assertAlmostEqual(float(r['rate_ns']),expected,delta=.005)

    def test_decks(self):
        for s in TUNED:
            svg=schematic(s)
            ElementTree.fromstring(svg)
            self.assertEqual(svg.count('OPA'),4)
            self.assertEqual(svg.count('RESET'),2)
            self.assertEqual(deck(s).count(' OPAx'),4)
            self.assertEqual(min(mean_board(s,True)[1])>0,s>=10)

    def test_uncertainty(self):
        rows=table('uncertainty.csv')
        self.assertEqual(len(rows),13)
        events=table('event_spread.csv')
        for r in rows:
            e=[q for q in events if q['S']==r['S']]
            self.assertEqual(len(e),230)
            x=[float(v['combined_ms']) for v in e]
            self.assertAlmostEqual(float(r['combined_opening_ms']),np.sqrt(np.mean(np.square(x))),places=7)
            self.assertAlmostEqual(float(r['combined_last_ms']),x[-1])
            self.assertAlmostEqual(float(r['combined_opening_ms']),np.linalg.norm(
                [float(r[k+'_opening_ms']) for k in ['small_caps','ground','bridges','active_lag',
                                                  'active_dc','calibration','noise']]),places=7)

    def test_noise(self):
        rows=table('ti_noise.csv')
        self.assertEqual(len(rows),36)
        self.assertLess(max(float(x['spectrum_check']) for x in rows),.02)
        for r in rows:
            if int(r['hz'])!=10*int(r['band_model_Hz']):continue
            self.assertGreater(float(r['opening_ms']),0)

    def test_transient(self):
        checks=table('direct_checks.csv')
        self.assertEqual(len(checks),27)
        for r in checks:
            limit=.4 if r['case']=='untrimmed' else .006
            self.assertLess(float(r['residual_opening_ms']),limit,r)
            if r['case']=='mean':
                summary=next(x for x in table('uncertainty.csv') if x['S']==r['S'])
                self.assertAlmostEqual(float(r['predicted_last_ms']),float(summary['board_bias_ms']),places=6)
