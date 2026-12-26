'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const problems = require('../examples/practice.json');
const models = require('..');

test('each practice link points to one well-formed problem', () => {
  assert.equal(new Set(problems.map(p => p.id)).size, problems.length);
  for (const p of problems) {
    assert.match(p.id, /^[a-z]+(?:-[a-z]+)*$/);
    assert.ok(p.title && p.hint && p.question && p.unit && p.steps.length >= 2);
    assert.ok(Object.hasOwn(models, p.model));
  }
  for (const key of Object.keys(models)) {
    assert.ok(problems.filter(p => p.model === key).length >= 2);
  }
});

for (const p of problems) {
  test('independent worked answer agrees with the calculator for ' + p.id, () => {
    const r = models[p.model](p.input);
    const calculated = p.key === 'chargeHours' ? r.requiredMWh * 1000 / p.input.loadKW : r[p.key];
    assert.ok(Math.abs(calculated - p.answer) <= 0.005, p.id + ' yielded ' + calculated);
  });
}

test('classroom cases match the instructor key and close the useful heat balance', () => {
  const base = problems.find(p => p.id === 'charge-time').input;
  for (const [hours, efficiencyPct, energy, mass, chargeTime] of [
    [72, 90, 57.6, 921.6, 80], [72, 100, 51.84, 829.44, 72], [36, 90, 28.8, 460.8, 40]
  ]) {
    const r = models.storage({...base, hours, efficiencyPct});
    assert.ok(Math.abs(r.requiredMWh - energy) < 1e-9);
    assert.ok(Math.abs(r.massT - mass) < 1e-9);
    assert.ok(Math.abs(r.requiredMWh / 0.72 - chargeTime) < 1e-9);
    const recovered = r.massT * 1000 * 1.5 * 150 * efficiencyPct / 100 / 3600000;
    assert.ok(Math.abs(recovered - hours * 0.72) < 1e-9);
  }
});

test('the workbook ships all examples and resolves both public issue templates', () => {
  const fs = require('node:fs');
  const path = require('node:path');
  const root = path.join(__dirname,'..');
  const html = fs.readFileSync(path.join(root, 'ChemE-Fieldbook.html'), 'utf8');
  for (const p of problems) assert.ok(html.includes(JSON.stringify(p).replaceAll('<', '\\u003c')));
  assert.ok(html.includes('v' + require('../package.json').version));
  for (const name of ['calculation.md','feedback.md']) {
    assert.ok(html.includes('/issues/new?template=' + name));
    assert.ok(fs.existsSync(path.join(root,'.github','ISSUE_TEMPLATE',name)));
  }
  assert.doesNotMatch(html, /\{\{[A-Z]+\}\}/);
});
