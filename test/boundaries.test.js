'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {exchanger, pipe} = require('../lib/models');

// Both capacity rates contain 4.18. The 2:1 mass ratio and a 50 K drop
// give an exact cold rise of 100 K, so the outlet touches the hot inlet.
const pinch = {hotInC:120, hotOutC:70, coldInC:20, hotKgS:1.3,
  coldKgS:0.65, hotCp:4.18, coldCp:4.18, uWm2K:600};

test('a zero hot-end approach cannot produce a finite exchanger area', () => {
  assert.throws(() => exchanger(pinch), /hot inlet/i);
  // A change in temperature origin cannot make the pinch feasible.
  assert.throws(() => exchanger({...pinch, hotInC:20, hotOutC:-30, coldInC:-80}), /hot inlet/i);
});
test('resolve a small positive approach and reject a real crossover', () => {
  const r = exchanger({...pinch, coldInC:19.999999});
  assert.ok(Math.abs(r.approach1K - 1e-6) < 1e-12);
  assert.throws(() => exchanger({...pinch, coldInC:20.000001}), /hot inlet/i);
});

function runAt(re, diameterMm) {
  const flowM3H = Math.PI * re * (diameterMm / 1000) * 0.001 * 3600 / 4000;
  return pipe({flowM3H, diameterMm, lengthM:100, densityKgM3:1000,
    viscosityMPas:1, roughnessMm:0});
}
test('pipe thresholds are stable across different unit conversions', () => {
  for (const d of [25, 50, 65, 100, 200]) {
    for (const [re, regime] of [[2300,'Transition'],[4000,'Turbulent'],[1e8,'Turbulent']]) {
      const r = runAt(re,d);
      assert.equal(r.regime, regime, 'Re ' + re + ' with diameter ' + d);
      assert.equal(r.reynolds, re);
      assert.equal(r.lossKPa === null, regime === 'Transition');
    }
  }
});
test('values physically adjacent to the exact thresholds retain their regime', () => {
  assert.equal(runAt(2299.999999, 50).regime, 'Laminar');
  assert.equal(runAt(2300.000001, 50).regime, 'Transition');
  assert.equal(runAt(3999.999999, 50).regime, 'Transition');
  assert.equal(runAt(4000.000001, 50).regime, 'Turbulent');
  assert.throws(() => runAt(1e8 + 0.0001, 50), /model limit/);
});

const {distillation} = require('../lib/models');
test('pure products give exact 100 percent recovery in the other stream', () => {
  // No light component leaves in the bottoms, even at a dilute 1% feed.
  const overhead = distillation({feedKmolH:100, zF:0.01, xD:0.09, xB:0});
  assert.equal(overhead.recoveryPct, 100);
  const bottoms = distillation({feedKmolH:100, zF:0.35, xD:1, xB:0.05});
  assert.equal(bottoms.heavyRecoveryPct, 100);
});

test('near-pure products preserve small losses and trace recoveries', () => {
  const almost = distillation({feedKmolH:100, zF:0.35, xD:0.999999, xB:0.000001});
  for (const p of [almost.recoveryPct, almost.heavyRecoveryPct]) {
    assert.ok(p < 100 && p > 99.99);
  }
  // The feed differs from the adjacent product by a single step at 0.5.
  const delta = 2 ** -53;
  const light = distillation({feedKmolH:100, zF:0.5+delta, xD:1, xB:0.5});
  const heavy = distillation({feedKmolH:100, zF:0.5-delta, xD:0.5, xB:0});
  for (const p of [light.recoveryPct, heavy.heavyRecoveryPct]) {
    assert.ok(Math.abs(p / (400 * delta) - 1) < 1e-12);
  }
});
