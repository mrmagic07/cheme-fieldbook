'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {spawnSync} = require('node:child_process');
const path = require('node:path');
const {exchanger, storage, pipe, distillation} = require('..');
const [hx, stock, line, col] = require('../examples/cases.json').map(c => c.input);
function near(actual, expected, tol = 1e-10) {
  assert.ok(Number.isFinite(actual) && Math.abs(actual - expected) <= tol * Math.max(1, Math.abs(expected)),
    actual + ' differs from ' + expected);
}
test('counterflow duty, outlet and area by hand', () => {
  const r = exchanger(hx);
  near(r.dutyKW, 720);
  near(r.coldOutC, 75);
  near(r.lmtdK, 15 / Math.log(75 / 60));
  near(r.areaM2, 17.85148410514);
});
test('equal end differences give their common limit', () => {
  const r = exchanger({...hx, coldKgS: 3});
  near(r.lmtdK, 60);
  near(r.areaM2, 20);
});
test('near-equal differences retain significant digits', () => {
  near(exchanger({...hx, coldKgS: 3.00000000001}).lmtdK, 60);
});
test('counterflow allows a cold outlet above the hot outlet', () => {
  near(exchanger({...hx, coldKgS: 2}).coldOutC, 120);
});
test('zero approach, negative approach and reverse duty are rejected', () => {
  for (const patch of [{coldKgS: 1.5}, {coldKgS: 1}, {coldInC: 90}, {hotOutC: 151}]) {
    assert.throws(() => exchanger({...hx, ...patch}), RangeError);
  }
});
test('subzero Celsius values above absolute zero work', () => {
  near(exchanger({...hx, coldInC: -50}).coldOutC, -5);
  assert.throws(() => exchanger({...hx, coldInC: -273.15}));
});
test('doubling U halves the required area', () => {
  near(exchanger({...hx, uWm2K: 1200}).areaM2, exchanger(hx).areaM2 / 2);
});
test('72 hour storage inventory and energy', () => {
  const r = storage(stock);
  near(r.deliveredMWh, 51.84);
  near(r.requiredMWh, 57.6);
  near(r.massT, 921.6);
  near(r.volumeM3, 512);
});
test('loss-free delivery and inverse temperature range scaling', () => {
  near(storage({...stock, efficiencyPct: 100}).requiredMWh, 51.84);
  near(storage({...stock, hotC: 350}).massT, 1843.2);
});
test('efficiency range and temperature ordering', () => {
  for (const patch of [{efficiencyPct: 0}, {efficiencyPct: 101}, {coldC: 425}, {coldC: -300}]) {
    assert.throws(() => storage({...stock, ...patch}), RangeError);
  }
});
function atRe(re) {
  // With D=0.1 m, rho=1000 kg/m³ and mu=1 mPa·s, velocity = Re / 100000.
  return {...line, densityKgM3: 1000, diameterMm: 100, flowM3H: re / 100000 * 3600 * (Math.PI * 0.1 ** 2 / 4)};
}
test('laminar result agrees with Hagen–Poiseuille', () => {
  const r = pipe(atRe(1000));
  assert.equal(r.regime, 'Laminar');
  near(r.darcy, 0.064);
  near(r.lossKPa * 1000, 32 * 0.001 * 100 * 0.01 / 0.1 ** 2);
});
test('transition result explicitly withholds uncertain quantities', () => {
  for (const re of [2301, 3000, 3999]) {
    const r = pipe(atRe(re));
    near(r.reynolds, re);
    assert.equal(r.regime, 'Transition');
    for (const key of ['darcy', 'lossKPa', 'hydraulicW']) assert.equal(r[key], null);
  }
  assert.equal(pipe(atRe(2299)).regime, 'Laminar');
  assert.equal(pipe(atRe(4001)).regime, 'Turbulent');
});
test('smooth turbulent pipe benchmark', () => {
  near(pipe({...atRe(100000), roughnessMm: 0}).darcy, 0.0179897730843);
});
test('Colebrook residual across flows and roughness ratios', () => {
  for (const re of [4100, 20000, 1e5, 1e6, 1e7, 9.9e7]) {
    for (const rr of [0, 1e-5, 0.001, 0.01, 0.05]) {
      const r = pipe({...atRe(re), roughnessMm: rr * 100});
      const x = 1 / Math.sqrt(r.darcy);
      near(x + 2 * Math.log10(rr / 3.7 + 2.51 * x / re), 0);
    }
  }
});
test('hydraulic power uses pressure in Pa and flow in m³/s', () => {
  const r = pipe(line);
  near(r.hydraulicW, r.lossKPa * 5);
  near(pipe({...line, lengthM: 200}).lossKPa, 2 * r.lossKPa);
});
test('reject unsupported relative roughness and Reynolds numbers', () => {
  for (const v of [-1, 4]) assert.throws(() => pipe({...line, roughnessMm: v}));
  assert.throws(() => pipe(atRe(1.1e8)));
});
test('distillate and complementary recoveries', () => {
  const r = distillation(col);
  near(r.distillateKmolH, 350 / 9);
  near(r.recoveryPct, 92.36111111111);
  near(r.heavyRecoveryPct, 96.75925925926);
});
test('overall and component balances close for 99 distinct feeds', () => {
  for (let i = 1; i < 100; i++) {
    const zF = i / 100, xB = zF / 3, xD = (1 + zF) / 2;
    const {distillateKmolH: d, bottomsKmolH: b} = distillation({...col, zF, xB, xD});
    near(d + b, 100);
    near(d * xD + b * xB, 100 * zF);
  }
});
test('pure product limits allowed, degenerate splits rejected', () => {
  near(distillation({...col, xD: 1, xB: 0}).recoveryPct, 100);
  for (const patch of [{xD: 0.4}, {xB: 0.42}, {zF: 40}, {xB: -1}, {xD: 1.1}]) {
    assert.throws(() => distillation({...col, ...patch}));
  }
});
test('strict API rejects missing, extra, nonnumeric and nonfinite inputs', () => {
  for (const patch of [{cp: NaN}, {cp: Infinity}, {cp: '1.5'}, {cP: 1.5}, {cp: undefined}]) {
    assert.throws(() => storage({...stock, ...patch}), TypeError);
  }
  assert.throws(() => pipe({}), TypeError);
  assert.throws(() => storage({...stock, hours: Number.MAX_VALUE}), RangeError);
});
const run = input => spawnSync(process.execPath, [path.join(__dirname, '..', 'cli.js'), '-'], {input, encoding:'utf8'});
test('CLI round trip', () => {
  const r = run(JSON.stringify(require('../examples/cases.json')));
  assert.equal(r.status, 0);
  const reports = JSON.parse(r.stdout);
  assert.equal(reports.length, 4);
  near(reports[0].output.dutyKW, 720);
});
test('CLI fails atomically with an indexed error', () => {
  const r = run(JSON.stringify([require('../examples/cases.json')[0], {model:'constructor'}]));
  assert.equal(r.status, 1);
  assert.equal(r.stdout, '');
  assert.match(r.stderr, /Case 2/);
});
test('coupled charging example conserves mass and energy', () => {
  const r = require('../examples/heat-recovery')(72);
  near(r.coldOutC, 425);
  near(r.areaM2, 24);
  near(r.chargeHours, 80);
  near(r.chargeHours * 3600 * 3.2, r.massT * 1000);
  near(r.dutyKW * r.chargeHours * 0.9 / 1000, r.deliveredMWh);
});
