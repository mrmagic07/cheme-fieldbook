"""Run short physical checks without NumPy, a network or a proprietary solver."""
from pathlib import Path
from tempfile import TemporaryDirectory
import math
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import run
import analyze


class Circulation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = TemporaryDirectory()
        cls.exe = run.build(cls.folder.name)
        cls.data = {}
        for tag, modes, ua, policy in [
                ('rest','CD','0','taper'), ('rated','CD','2500','taper'),
                ('limited','C','900','taper'), ('cold','D','2500','constant'),
                ('full_c','C','6500','taper'), ('full_d','D','6500','taper')]:
            settings = dict(run.CASES['taper'], case=tag, modes=modes,
                            UA_W_K_m=ua, policy=policy)
            run.run(cls.exe, settings, cls.folder.name, seconds=30)
            cls.data[tag] = analyze.read_csv(Path(cls.folder.name)/(tag+'.csv'))

    @classmethod
    def tearDownClass(cls):
        cls.folder.cleanup()

    def test_isothermal_rest(self):
        for r in self.data['rest']:
            self.assertAlmostEqual(r['mean_C'], 290, places=7)
            self.assertAlmostEqual(r['flow_kg_s_m'], 0., places=7)
            self.assertEqual(r['energy_J_m'], 0.)

    def test_signed_oil_and_salt_exchange(self):
        for r in self.data['rated']:
            sign = 1 if r['mode'] == 'C' else -1
            self.assertGreater(sign*(r['oil_in_C']-r['oil_out_C']), 0.)
            self.assertAlmostEqual(r['actual_W_m'],
                sign * 2640 * (r['oil_in_C']-r['oil_out_C']), places=5)
            self.assertLess(abs(r['hx_error_J_m']), .01)
            self.assertLess(abs(r['energy_error_J_m']), .01)
            self.assertLess(abs(r['oil_error_J_m']), .01)
            self.assertLess(r['flow_error_kg_s_m'], 1e-7)

    def test_no_reset_of_temperature_on_reversal(self):
        rows = self.data['rated']
        self.assertGreater(rows[5]['mean_C'], 290.2)
        self.assertAlmostEqual(rows[6]['mean_C'],
            rows[5]['mean_C']-rows[6]['energy_J_m']/analyze.CAPACITY, places=7)
        # After only 30 s of charge, the cold exchanger cannot meet the whole
        # reverse request. Its energy shortfall must remain in the tank.
        self.assertGreater(rows[-1]['limited_s'], 0.)
        self.assertGreater(rows[-1]['mean_C'], 290)
        self.assertAlmostEqual(rows[-1]['mean_C'], 290 +
            (rows[5]['energy_J_m']-rows[-1]['energy_J_m'])/analyze.CAPACITY, places=7)
        self.assertGreater(rows[-1]['Tmax_C']-rows[-1]['Tmin_C'], 1.)

    def test_load_integral(self):
        for r in self.data['full_c'] + self.data['full_d']:
            self.assertEqual(r['limited_s'], 0.)
            t = r['t_s']
            self.assertAlmostEqual(r['energy_J_m'], .0304*(1e6*t-400*t*t), places=4)
        self.assertAlmostEqual(self.data['cold'][-1]['energy_J_m'], 18726.4*30, places=4)
        self.assertLess(self.data['cold'][-1]['mean_C'], 300)

    def test_physical_limit(self):
        row = self.data['limited'][0]
        limit = -2640*math.expm1(-900/2640)*30
        self.assertLessEqual(row['actual_W_m'], limit)
        self.assertLess(row['actual_W_m'], row['requested_W_m'])
        self.assertAlmostEqual(row['gate'], 1, places=6)
        self.assertAlmostEqual(row['limited_s'], 5.)

    def test_invalid_time_step(self):
        r = subprocess.run([str(self.exe),'C','taper','40','0.07','5','900','0','1',
                            str(Path(self.folder.name)/'bad')],capture_output=True)
        self.assertNotEqual(r.returncode, 0)

    def test_integrity_checker_rejects_incomplete_data(self):
        with self.assertRaises(ValueError):
            analyze.summarize('taper', self.data['rated'])


class Controller(unittest.TestCase):
    def test_controller_against_energy_and_bounds(self):
        with TemporaryDirectory() as tmp:
            exe = Path(tmp) / ('law.exe' if sys.platform == 'win32' else 'law')
            subprocess.run([run.os.environ.get('CXX','g++'),'-std=c++17',
                str(ROOT/'tests/law.cpp'),'-o',str(exe)],check=True)
            subprocess.run([str(exe)], check=True)


if __name__ == '__main__':
    unittest.main()
