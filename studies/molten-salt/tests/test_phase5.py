"""Fast regression checks for the multi-cycle extension."""
import csv
import math
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

BASE = Path(__file__).resolve().parents[1]
HERE = BASE/'phase5'
sys.path.insert(0,str(HERE))
import analyze_cycles as a
import simulate as sim
import draw


def rows(stem):
    with (HERE/'results'/(stem+'.csv')).open(newline='') as fp:
        return list(csv.DictReader(fp))


class Cycling(unittest.TestCase):
    def test_cutoff_and_energy_units(self):
        samples = [dict(oil_C=t,actual_W_m=24000.) for t in (278.24,278.25,278.26)]
        self.assertEqual(a.credit(samples,278.25),(10,.24))
        self.assertEqual(a.credit(samples,278.27),(0,0.))
        self.assertEqual(a.credit(samples,278.24),(15,.36))

    def test_audit_rejects_bad_oil_and_missing_heat(self):
        # Independently construct a lossless leg with exact commanded duty.
        case = sim.CASES['insulated']
        history = []
        heat = 0.
        for i,power in enumerate(sim.PLAN.powers(),1):
            heat += power*5
            history.append(dict(leg='D',policy='guarded',t_s=i*5,request_W_m=power,
                                actual_W_m=power,oil_C=269.8+power/(2640.*1.03),
                                heat_MJ_m=heat/1e6,limited_s=0.,peak_cfl=.1,
                                max_div_s_inv=0.,flow_error_kg_s_m=0.,error_J_m=0.,
                                min_C=270.,mean_C=295.-heat/a.CAP,max_C=310.))
        def verify():
            return a.check_leg('synthetic',case,history,False,295.,295.-heat/a.CAP,heat,0.,0.)
        self.assertAlmostEqual(verify(),a.TARGET,delta=1e-5)
        history[45]['oil_C'] += .01
        with self.assertRaisesRegex(ValueError,'oil enthalpy'):
            verify()
        history[45]['oil_C'] -= .01
        history[73]['heat_MJ_m'] -= .001
        with self.assertRaisesRegex(ValueError,'integral'):
            verify()

    def test_preview_reversals(self):
        with TemporaryDirectory() as temp:
            out = Path(temp)
            sim.run(sim.build(out),out,'reference',2,30)
            ledger = list(a.read(out/'reference_inventory.csv'))
            raw = list(a.read(out/'reference.csv'))
            self.assertEqual(len(ledger),2)
            self.assertEqual(len(raw),24)
            self.assertEqual([r['leg'] for r in raw],(6*['C']+6*['D'])*2)
            self.assertEqual(ledger[0]['end_C'],ledger[1]['start_C'])
            self.assertNotAlmostEqual(ledger[1]['start_C'],290.,places=4)
            for b in ledger:
                self.assertGreater(b['wall_D_J_m'],0)
                self.assertGreater(b['wall_C_J_m'],0)
                delta = b['absorbed_J_m']-b['delivered_J_m']-b['wall_C_J_m']-b['wall_D_J_m']
                self.assertAlmostEqual(delta,a.CAP*(b['end_C']-b['start_C']),delta=.001)
            with self.assertRaisesRegex(ValueError,'incomplete history'):
                a.audit(out,'reference',2)

    def test_cycle_closure_and_chaining(self):
        data = rows('cycles')
        summary = rows('totals')
        self.assertEqual(len(data),len(sim.CASES)*sim.CYCLES)
        self.assertEqual(len(summary),len(sim.CASES))
        for name,case in sim.CASES.items():
            run = [r for r in data if r['case']==name]
            final = next(r for r in summary if r['case']==name)
            self.assertEqual(len(run),sim.CYCLES)
            start,previous_loss,previous_gap = 290.,0.,0.
            for i,r in enumerate(run,1):
                self.assertEqual(int(r['cycle']),i)
                self.assertAlmostEqual(float(r['start_C']),start,places=6)
                qin,qout,loss = [float(r[key])*1e6 for key in ('in_MJ_m','out_MJ_m','wall_MJ_m')]
                expected_offset = max(0.,min(3500.,((290.-start)*a.CAP+previous_loss+previous_gap)/960))
                offset = float(r['boost_W_m'])
                self.assertAlmostEqual(offset,expected_offset if case.control else 0.,delta=.001)
                previous_loss,previous_gap = loss,max(0.,a.TARGET+960.*offset-qin)
                end = float(r['end_C'])
                self.assertAlmostEqual(qin-qout-loss,a.CAP*(end-start),delta=.06)
                self.assertTrue(0<=float(r['qualified_MJ_m'])<=qout/1e6+1e-7)
                self.assertTrue(0<=float(r['peak_cfl'])<.85)
                self.assertLess(abs(float(r['closure_J_m'])),.02)
                start = end
            for key,col in [('in_MJ_m','qin_MJ_m'),('out_MJ_m','qout_MJ_m'),('wall_MJ_m','loss_MJ_m'),
                            ('qualified_MJ_m','qualified_MJ_m')]:
                self.assertAlmostEqual(math.fsum(float(r[key]) for r in run),float(final[col]),delta=1e-6)

    def test_threshold_monotonicity(self):
        checks = rows('thresholds')
        self.assertEqual(len(checks),len(sim.CASES)*sim.CYCLES*len(a.CUTS))
        for r in rows('cycles'):
            seq = [z for z in checks if (z['case'],z['cycle'])==(r['case'],r['cycle'])]
            self.assertEqual(tuple(float(z['threshold_C']) for z in seq),a.CUTS)
            for col in ('qualified_s','qualified_MJ_m'):
                values = [float(z[col]) for z in seq]
                self.assertEqual(values,sorted(values,reverse=True))
                self.assertEqual(values[a.CUTS.index(278.25)],float(r[col]))
            for z in seq:
                if float(z['threshold_C'])>float(r['peak_oil_C'])+1e-7:
                    self.assertEqual(float(z['qualified_MJ_m']),0.)

    def test_tracked_plot(self):
        from xml.etree import ElementTree
        saved = (HERE/'results/summary.svg').read_text(encoding='utf8')
        self.assertEqual(draw.draw(HERE/'results'),saved)
        self.assertEqual(len(ElementTree.fromstring(saved).findall('.//{*}polyline')),6)

    def test_phase4_reproduction(self):
        data = rows('cycles')
        first = {r['case']:r for r in data if r['cycle']=='1'}
        with (BASE/'phase4/results/tank.csv').open(newline='') as fp:
            old = {(r['case'],r['leg'],r['policy']):r for r in csv.DictReader(fp)}
        for name,prev in [('nominal_oil','loss'),('insulated','stress')]:
            for key,col in [('hot_C','C'),('end_C','D')]:
                prior = old[prev,col,'taper' if col=='C' else 'guarded']
                self.assertAlmostEqual(float(first[name][key]),float(prior['mean_end_C']),delta=1e-6)
        for key in ('end_C','qualified_MJ_m','field_rms_K','wall_MJ_m','in_MJ_m'):
            self.assertEqual(first['reference'][key],first['recharge'][key])
        self.assertAlmostEqual(float(first['reference']['qualified_MJ_m']),11.781)
        self.assertAlmostEqual(float(first['taper']['qualified_MJ_m']),8.140816)
        self.assertAlmostEqual(float(first['nominal_oil']['qualified_MJ_m']),12.0045024)


if __name__=='__main__':
    unittest.main()
