"""Rebuild the constant-property cube comparison with Leong et al. (1999)."""
import csv
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
# Side heating (90 degrees), cold face. The half-widths are reported 95% limits.
# Table 1, https://people.ryerson.ca/weyleong/benchmark/benchmark1.html
EXP = {10000: (1.520,.015), 40000: (2.337,.020), 100000: (3.097,.028)}
CASES = [(n,ra,.065) for n in (12,18,24) for ra in EXP]
CASES += [(18,100000,.0325),(32,100000,.09)]


def compile_cpp(folder, name):
    exe = Path(folder)/(name + ('.exe' if os.name == 'nt' else ''))
    subprocess.run([os.environ.get('CXX','g++'), '-O3','-ffp-contract=off','-std=c++17','-Wall','-Wextra',
                    '-Wpedantic',str(ROOT/'src'/(name+'.cpp')),'-o',str(exe)],check=True)
    return exe


def evaluate(exe, case):
    n,ra,dt = case
    raw = subprocess.check_output([str(exe),str(n),str(ra),str(dt),'0.30'],text=True)
    data = raw.strip().split(',')
    nu, hot, drift = map(float,data[4:7])
    measured, bound = EXP[ra]
    if abs(nu-hot) > 1e-6 or drift > .0001:
        raise ValueError('Not at steady state '+raw)
    print(n,ra,dt,nu,flush=True)
    return data+[measured,bound,round(100*(nu/measured-1),5),int(abs(nu-measured)<=bound)]


def main():
    with TemporaryDirectory() as folder:
        exe = compile_cpp(folder,'cube')
        with ThreadPoolExecutor(max_workers=2) as pool:
            rows = list(pool.map(lambda c: evaluate(exe,c),CASES))
    with (ROOT/'results/air.csv').open('w',newline='') as fp:
        out = csv.writer(fp,lineterminator='\n')
        out.writerow('cells_per_side,Ra,dt_over_h2,end_tau,Nu_cold,Nu_hot,late_change,peak_depth_speed,peak_cfl,max_div,Nu_measured,halfwidth95,error_pct,in_interval'.split(','))
        out.writerows(rows)


if __name__ == '__main__':
    main()
