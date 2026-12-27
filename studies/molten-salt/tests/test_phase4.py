"""Small 3D and optimization checks for the normal repository workflow."""
import csv
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import subprocess
import sys
import unittest

HERE=Path(__file__).resolve().parents[1]/'phase4'
sys.path.insert(0,str(HERE))
import audit
import compare
import check_air
import optimize
import run3d


class Schedules(unittest.TestCase):
    def test_frontiers_and_second_objective(self):
        for filename, threshold in [('frontier',21780.),('guarded_frontier',optimize.STRESS_POWER)]:
            full=optimize.search(threshold)
            self.assertEqual(len(full),95501)
            front=list(optimize.frontier(full))
            with (HERE/'results'/(filename+'.csv')).open(newline='') as fp:
                saved=list(csv.DictReader(fp))
            self.assertEqual(len(saved),len(front))
            previous=(-1,-1)
            for record,r in zip(saved,front):
                for key in r:
                    self.assertAlmostEqual(float(record[key]),r[key],delta=1e-5)
                self.assertGreater(r['service_MJ_m'],previous[0])
                self.assertGreater(r['span_K'],previous[1])
                previous=(r['service_MJ_m'],r['span_K'])
                plan=optimize.Plan(r['high_W_m'],r['hold_bins'],r['ramp_bins'])
                p=plan.powers()
                self.assertEqual(len(p),192)
                self.assertAlmostEqual(math.fsum(p)*5,17977344,places=5)
                self.assertGreaterEqual(min(p),6000-1e-6)
                self.assertLessEqual(max(p),30400)
                self.assertLessEqual(max(abs(a-b) for a,b in zip(p,p[1:])),500.000001)
                self.assertAlmostEqual(5e-6*sum(q for q in p if q>=threshold-1e-7),r['service_MJ_m'])
            best=optimize.choose(front,4)
            self.assertAlmostEqual(best.score(threshold)['service_MJ_m'],
                max(r['service_MJ_m'] for r in full if r['span_K']<=4+1e-10))

    def test_delivery_evidence(self):
        with (HERE/'results/tank.csv').open(newline='') as f:
            legs={(r['case'],r['leg'],r['policy']):r for r in csv.DictReader(f)}
        with (HERE/'results/service.csv').open(newline='') as f:
            checks=list(csv.DictReader(f))
        self.assertEqual(len(legs),23)
        self.assertEqual(len(checks),105)
        for r in checks:
            ch=legs[r['case'],'C','taper']
            dis=legs[r['case'],'D',r['policy']]
            self.assertAlmostEqual(float(ch['inventory_MJ_m'])+float(dis['inventory_MJ_m']),
                                   float(r['inventory_drift_MJ_m']),places=7)
            self.assertLessEqual(float(r['qualifying_MJ_m']),float(dis['heat_MJ_m'])+1e-8)
            if float(dis['max_oil_C']) < float(r['threshold_C'])-1e-7:
                self.assertEqual(float(r['qualifying_MJ_m']),0)
        self.assertEqual(compare.draw(),(HERE/'results/comparison.svg').read_text(encoding='utf8'))

    def test_credit_definition(self):
        rows=[dict(leg=m,oil_C=t,actual_W_m=20000) for m,t in
              [('C',310),('D',278.25),('D',278.249),('D',279)]]
        sec,mj=audit.credit(rows,278.25)
        self.assertEqual(sec,10)
        self.assertAlmostEqual(mj,.2)
        with self.assertRaises(ValueError):
            audit.check_history('base',rows)

    def test_benchmark_intervals(self):
        with (HERE/'results/air.csv').open(newline='') as fp:
            rows=list(csv.DictReader(fp))
        self.assertEqual(len(rows),len(check_air.CASES))
        for r in rows:
            ref,width=check_air.EXP[int(r['Ra'])]
            nu=float(r['Nu_cold'])
            self.assertAlmostEqual(100*(nu/ref-1),float(r['error_pct']),delta=1e-5)
            self.assertEqual(abs(nu-ref)<=width,bool(int(r['in_interval'])))


class FiniteVolumes(unittest.TestCase):
    def test_cube_conduction_and_buoyancy(self):
        with TemporaryDirectory() as t:
            exe=check_air.compile_cpp(t,'cube')
            at_rest=subprocess.check_output([str(exe),'8','0','.065','.02'],text=True)
            fields=list(map(float,at_rest.strip().split(',')))
            self.assertAlmostEqual(fields[4],1.)
            self.assertEqual(fields[7],0.)
            calc=check_air.evaluate(exe,(12,10000,.065))
            self.assertAlmostEqual(float(calc[4]),1.5638517,delta=.00005)
            self.assertGreater(float(calc[7]),0.)

    def test_salt_and_six_wall_heat_loss(self):
        with TemporaryDirectory() as t:
            folder=Path(t)
            exe=check_air.compile_cpp(t,'tank3')
            standard=run3d.plan_file(folder/'a',optimize.Plan(21912.,123,20))
            guarded=run3d.plan_file(folder/'b',optimize.Plan(23100.,102,20))
            for preset in ('preview','loss'):
                run3d.run(exe,preset,folder,standard,guarded,seconds=10)
                rows=list(audit.records(folder/(preset+'.csv')))
                self.assertEqual(len(rows),4 if preset=='preview' else 6)
                for i,r in enumerate(rows):
                    self.assertLess(abs(r['error_J_m']),.01)
                    self.assertLess(r['max_div_s_inv'],1e-7)
                    self.assertLess(r['flow_error_kg_s_m'],1e-7)
                    sign=1 if i<2 else -1
                    start=290 if i<2 else rows[1]['mean_C']
                    loss=sign*r['heat_MJ_m']*1e6-audit.CAPACITY*(r['mean_C']-start)
                    if preset=='preview':
                        self.assertAlmostEqual(loss,0,delta=.01)
                    else:
                        self.assertGreater(loss,1000)
                self.assertGreater(rows[1]['peak_depth_m_s'],0)
                self.assertGreater(rows[1]['depth_span_K'],0)


if __name__=='__main__':
    unittest.main()
