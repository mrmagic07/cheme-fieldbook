"""Build and run cases from the phase-three matrix with the Python standard library."""
import argparse
import csv
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
with (ROOT / 'cases.csv').open(newline='') as fp:
    CASES = {row['case']: row for row in csv.DictReader(fp)}


def build(folder, extra=()):
    exe = Path(folder) / ('tank.exe' if os.name == 'nt' else 'tank')
    subprocess.run([os.environ.get('CXX', 'g++'), '-std=c++17', '-O3', '-Wall', '-Wextra',
                    '-Wpedantic', *extra, str(ROOT / 'src/tank.cpp'), '-o', str(exe)], check=True)
    return exe


def run(exe, row, directory, *, seconds=None):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    case = row['case']
    options = [row[key] for key in ('modes', 'policy', 'level', 'step_s', 'seconds',
                                    'UA_W_K_m', 'gain_W_K_m', 'stepped')]
    if seconds is not None:
        options[4] = str(seconds)
    with TemporaryDirectory(dir=directory) as tmp:
        temp = Path(tmp) / case
        result = subprocess.run([str(exe), *options, str(temp)], check=True, stderr=subprocess.PIPE, text=True)
        for suffix in ('.csv', '_profiles.csv'):
            (Path(tmp) / (case + suffix)).replace(directory / (case + suffix))
    print(case, result.stderr.strip(), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', nargs='*', help='One or more IDs or all. Default is a 30 s preview.')
    parser.add_argument('--jobs', type=int, default=2)
    parser.add_argument('--output', type=Path, default=ROOT / 'runs')
    args = parser.parse_args()
    if set(args.cases) - {'all'} - CASES.keys() or args.jobs < 1:
        parser.error('Use names from cases.csv and a positive number of jobs')
    names = list(CASES) if 'all' in args.cases else list(dict.fromkeys(args.cases))
    with TemporaryDirectory() as tmp:
        exe = build(tmp)
        if not names:
            run(exe, dict(CASES['feedback'], case='preview', modes='CD'), args.output, seconds=30)
            return
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            list(pool.map(lambda name: run(exe, CASES[name], args.output), names))


if __name__ == '__main__':
    main()
