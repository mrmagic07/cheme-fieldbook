"""Build and run independent cycling cases. Each run retains every 5 s reading."""
import argparse
import concurrent.futures as cf
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'phase4'))
from optimize import Plan
from run3d import plan_file


class Case(NamedTuple):
    policy: str = 'guarded'
    stress: int = 1
    wall: float = 1.
    control: int = 0
    ua: float = 2500.
    layers: int = 4
    dt: float = .1


CASES = {
    'insulated': Case(wall=0.),
    'reference': Case(),
    'recharge': Case(control=1),
    'taper': Case(policy='taper'),
    'nominal_oil': Case(stress=0),
    'higher_loss': Case(wall=1.5),
    'higher_loss_recharge': Case(wall=1.5,control=1),
    'weak_bank': Case(ua=900.),
    'weak_bank_recharge': Case(ua=900.,control=1),
    'depth': Case(layers=8),
    'depth_recharge': Case(layers=8,control=1),
}
PLAN = Plan(23100.,102,20)
CYCLES = 8


def build(folder):
    exe = folder/('cycles.exe' if os.name=='nt' else 'cycles')
    subprocess.run([os.environ.get('CXX','g++'),'-O3','-ffp-contract=off','-std=c++17',
                    '-Wall','-Wextra','-Wpedantic',str(HERE/'cycles.cpp'),'-o',str(exe)],check=True)
    return exe,plan_file(folder/'plan.txt',PLAN)


def run(binary, output, name, count, seconds=960):
    exe,plan = binary
    case = CASES[name]
    flags = [exe,output/name,count,case.policy,plan,*case[1:],seconds]
    subprocess.run([str(v) for v in flags],check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases',nargs='*',help='one or more case names, or all')
    parser.add_argument('--cycles',type=int,default=CYCLES)
    parser.add_argument('--jobs',type=int,default=1)
    parser.add_argument('--output',type=Path,default=HERE/'output')
    args = parser.parse_args()
    names = list(CASES) if args.cases==['all'] else args.cases
    if len(set(names))!=len(names) or set(names)-CASES.keys() or args.jobs<1:
        parser.error('Select distinct cases from '+', '.join(CASES)+' and a positive job count')
    if not 1 <= args.cycles <= 100:
        parser.error('Select a cycle count from 1 to 100')
    args.output.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as work:
        binary = build(Path(work))
        if not names:
            print('Preview only. Two 30-second charges and discharges.')
            preview = args.output/'preview'
            preview.mkdir(exist_ok=True)
            run(binary,preview,'reference',2,30)
            return
        with cf.ThreadPoolExecutor(max_workers=args.jobs) as pool:
            jobs = {pool.submit(run,binary,args.output,name,args.cycles):name for name in names}
            for task in cf.as_completed(jobs):
                task.result()
                print(jobs[task], 'completed',flush=True)


if __name__=='__main__':
    main()
