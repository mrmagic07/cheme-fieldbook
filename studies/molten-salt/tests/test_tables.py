"""Independent checks on the packaged tables. A full CFD rerun is optional."""
import csv
import math
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from chart import graphic
from analyze import service


def rows(path):
    with (ROOT/path).open(newline='') as file:
        return list(csv.DictReader(file))


class PublishedTables(unittest.TestCase):
    def test_matrix_and_cycle_balances(self):
        matrix = rows('cases.csv')
        legs = rows('results/legs.csv')
        pairs = rows('results/cycles.csv')
        self.assertEqual([(r['case'], int(r['leg']), r['mode']) for r in legs],
                         [(r['case'], i, m) for r in matrix for i, m in enumerate(r['modes'], 1)])
        expected = [(r['case'], i//2+1) for r in matrix for i in range(0,len(r['modes']),2)
                    if r['modes'][i:i+2] == 'CD']
        self.assertEqual([(r['case'], int(r['cycle'])) for r in pairs], expected)
        for p in pairs:
            self.assertAlmostEqual(float(p['charge_MJ_m']) - float(p['discharge_MJ_m']),
                                   float(p['inventory_change_MJ_m']), places=6)
            self.assertAlmostEqual(float(p['oil_exergy_in_MJ_m'])-float(p['oil_exergy_out_MJ_m'])
                                   -float(p['inventory_exergy_change_MJ_m']),
                                   float(p['thermal_destruction_MJ_m']), places=6)
            self.assertGreater(float(p['thermal_destruction_MJ_m']), 0.)

    def test_sampled_oil_duty_and_schedules(self):
        data = rows('results/samples.csv')
        self.assertEqual(len(data), 3 * 4 * 32)
        for r in data:
            t = float(r['t_s'])
            p = float(r['actual_W_m'])
            supply = 320 if r['mode']=='C' else 270
            self.assertAlmostEqual(p, abs(supply-float(r['oil_out_C']))*2640, delta=.002)
            if r['case'] == 'constant':
                self.assertAlmostEqual(p, 18726.4)
            if r['case'] == 'taper':
                self.assertAlmostEqual(p, .0304*(1e6 - 800*(t-2.5)))
            self.assertTrue(math.isfinite(float(r['salt_out_C'])))

    def test_minimum_temperature_credits_and_units(self):
        # Include equality, exclude charging, count non-contiguous intervals.
        example = [dict(leg=1, mode="C", oil_out_C=310, actual_W_m=2000)]
        example.extend(dict(leg=2, mode="D", oil_out_C=t, actual_W_m=1000)
                       for t in [277, 276.9, 278])
        record, = service('example', example, thresholds=[277])
        self.assertEqual(record['qualifying_s'], 10)
        self.assertAlmostEqual(record['qualifying_MJ_m'], .01)
        table = rows('results/service.csv')
        self.assertEqual(len(table), 51)
        for r in table:
            if r['case'] == 'constant':
                self.assertEqual(int(r['qualifying_s']), 960 if int(r['min_oil_C']) <= 277 else 0)

    def test_chart_is_current(self):
        self.assertEqual(graphic(ROOT/'results/legs.csv'),
                         (ROOT/'docs/outlets.svg').read_text(encoding='utf-8'))
