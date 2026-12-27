'use strict';
// Full Phase 4 release check. The two existing Node versions split the
// benchmark and tank suites. Only the small, public summary tables are logged.
const test = require('node:test');
const { execFileSync } = require('node:child_process');

test('reproduce the Phase 4 numerical results', { timeout: 265000 }, () => {
  const mode = Number(process.versions.node.split('.')[0]) >= 24 ? 'tank' : 'air';
  const replay = `
from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
import sys
import subprocess
print(subprocess.check_output(['g++','--version'], text=True).splitlines()[0])
from check_air import compile_cpp
from optimize import ROOT, choose, frontier, search, STRESS_POWER, write_csv
from run3d import SETUPS, plan_file, run
import audit, check_air
results = ROOT/'results'
results.mkdir(exist_ok=True)
def show(name):
    for line in (results/(name+'.csv')).read_text().splitlines():
        print('study4', name, line)
if sys.argv[1]=='air':
    check_air.main()
    show('air')
    for key, candidates in [('frontier',search()),('guarded_frontier',search(STRESS_POWER))]:
        assert len(candidates)==95501
        front = list(frontier(candidates))
        write_csv(results/(key+'.csv'),front)
        show(key)
else:
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        exe = compile_cpp(folder,'tank3')
        standard = plan_file(folder/'standard',choose(frontier(search())))
        guard = plan_file(folder/'guard',choose(frontier(search(STRESS_POWER))))
        def solve(case):
            run(exe,case,folder,standard,guard)
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(solve,['plane','base','depth','timestep','stress','limited','loss','guard']))
        sys.argv=['audit.py','--input',tmp]
        audit.main()
        for name in ('tank','service','traces'):
            show(name)
`;
  const result = execFileSync('python3', ['-c', replay, mode], {
    cwd: __dirname, encoding: 'utf8', timeout: 258000, maxBuffer: 1024*1024
  });
  for (const line of result.trim().split('\n')) console.log(line);
});
