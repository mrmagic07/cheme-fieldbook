'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {join} = require('node:path');
const models = require('..');
const questions = require('../examples/challenge.json');
const problems = require('../examples/practice.json');

test('the challenge covers all four models with a single changed input per question', () => {
  const seen = new Set();
  for (const q of questions) {
    const source = problems.find(p => p.id === q.source);
    assert.ok(source);
    assert.equal(Object.keys(q.change).length, 1);
    assert.deepEqual(Object.keys(q.change).filter(k => source.input[k] === q.change[k]), []);
    assert.equal(new Set(q.options).size, 4);
    assert.ok(Number.isInteger(q.correct) && q.options[q.correct]);
    assert.ok(q.why && q.experiment);
    seen.add(source.model);
  }
  assert.equal(questions.length,4);
  assert.deepEqual(seen, new Set(Object.keys(models)));
});

// Independent hand results protect both the option text and the worked values.
const expected = {
  'viscous-flow':['It falls to one sixteenth', 10.24, 10.24 / 16],
  'charge-time':['10%', 921.6, 921.6 * 0.90],
  'equal-approaches':['10 m²', 720000 / (600 * 60), 720000 / (1200 * 60)],
  recovery:['It decreases', 100 * 42.5 / 45, 100 * (40 / 0.9) * 0.95 / 45]
};
for (const q of questions) {
  test(q.title + ' agrees with the hand calculation and both calculator states', () => {
    const [answer, original, changed] = expected[q.source];
    const p = problems.find(p => p.id === q.source);
    assert.equal(q.options[q.correct],answer);
    assert.deepEqual(q.values,[original,changed].map(v => +v.toFixed(2)));
    for (const [input,target] of [[p.input,original],[{...p.input,...q.change},changed]]) {
      const result = models[p.model](input);
      if (p.model === 'pipe') assert.equal(result.regime,'Laminar');
      assert.ok(Math.abs(result[q.key] - target) < 1e-8);
    }
  });
}
test('the offline copy includes all scenarios, a share link and no network access for answers', () => {
  const html = readFileSync(join(__dirname,'../ChemE-Fieldbook.html'),'utf8');
  const readme = readFileSync(join(__dirname,'../README.md'),'utf8');
  assert.ok(html.includes(JSON.stringify(questions).replaceAll('<','\\u003c')));
  const target = readme.match(/\((https:\/\/[^)]+\/#challenge)\)/)[1];
  assert.ok(html.includes("'" + target + "'"));
  assert.match(html, /default-src 'none'/);
  assert.match(html, /form-action 'none'/);
  assert.doesNotMatch(html, /\b(?:fetch|sendBeacon|WebSocket|XMLHttpRequest)\s*\(/);
});
