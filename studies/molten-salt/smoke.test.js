'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { spawnSync } = require('node:child_process');

// Keep the workbook usable for contributors without the optional study toolchain.
test('molten salt study, controller and physical balances', { timeout: 150000 }, (t) => {
  const python = process.platform === 'win32' ? 'python' : 'python3';
  for (const name of [python, process.env.CXX || 'g++']) {
    const probe = spawnSync(name, ['--version'], { encoding: 'utf8' });
    if (probe.error?.code === 'ENOENT' && !process.env.GITHUB_ACTIONS) {
      return t.skip('Optional numerical tests require Python 3 and a C++17 compiler');
    }
    assert.equal(probe.status, 0, 'Required tool unavailable ' + name);
  }
  const run = spawnSync(python, ['-m', 'unittest', 'discover', '-s', 'tests', '-v'], {
    cwd: __dirname, timeout: 120000, encoding: 'utf8',
  });
  if (run.error) throw run.error;
  assert.equal(run.status, 0, run.stdout + run.stderr);
});
