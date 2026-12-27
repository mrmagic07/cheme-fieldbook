"""Recalculate the 3D simulations. The output folder also contains field snapshots."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import subprocess
from optimize import ROOT, search, choose, frontier, STRESS_POWER
from check_air import compile_cpp

SETUPS = {
    'base': (.035,4,.10,2500,'taper,feedback,constant,chosen'),
    'limited': (.035,4,.10,900,'taper,chosen'),
    'depth': (.035,8,.10,2500,'chosen'),
    'timestep': (.035,4,.05,2500,'chosen'),
    'guard': (.035,4,.10,2500,'guarded'),
    'stress': (.035,4,.10,2500,'chosen,guarded,taper'),
    'plane': (.025,4,.05,2500,'chosen'),
    'loss': (.035,4,.10,2500,'chosen,guarded'),
    'preview': (.035,4,.10,2500,'chosen')
}


def plan_file(path, plan):
    path.write_text(''.join(f'{v:.13f}\n' for v in plan.powers()))
    return path


def run(exe, preset, folder, plan, guarded, seconds=960):
    h,depth,dt,ua,policies = SETUPS[preset]
    subprocess.run(list(map(str,[exe,h,depth,dt,ua,seconds,policies,plan,folder/preset,
                                 guarded,int(preset=='stress'),int(preset=='loss')])),check=True)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', nargs='*', help='base, limited, depth, timestep, guard, stress, plane, loss or all')
    parser.add_argument('--output', type=Path, default=ROOT/'output')
    args=parser.parse_args()
    names = list(SETUPS)[:-1] if 'all' in args.cases else args.cases or ['preview']
    if not set(names) <= SETUPS.keys():
        parser.error('Unknown case')
    args.output.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as tmp:
        exe=compile_cpp(tmp,'tank3')
        front=list(frontier(search()))
        plan=plan_file(Path(tmp)/'plan.txt',choose(front))
        guarded=plan_file(Path(tmp)/'guarded.txt',choose(frontier(search(STRESS_POWER))))
        for name in names:
            run(exe,name,args.output,plan,guarded,30 if name=='preview' else 960)
