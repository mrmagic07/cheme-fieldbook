'use strict';
const {test, before, after} = require('node:test');
const assert = require('node:assert/strict');
const {execFileSync} = require('node:child_process');
const {mkdtempSync, readFileSync, rmSync} = require('node:fs');
const {tmpdir} = require('node:os');
const {join} = require('node:path');
const {Script} = require('node:vm');

const root = join(__dirname, '..');
const out = mkdtempSync(join(tmpdir(), 'cheme-site-'));
let html;
before(() => {
  execFileSync(process.execPath, [join(root, 'site/build.mjs'), out]);
  html = readFileSync(join(out, 'index.html'), 'utf8');
});
after(() => rmSync(out, {recursive:true, force:true}));

test('the hosted workbook has valid inline scripts and no external scripts', () => {
  assert.doesNotMatch(html, /<script[^>]*\bsrc=/i);
  const scripts = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)];
  assert.ok(scripts.length > 0);
  new Script(scripts.map(match => match[1]).join('\n'));
});

test('every website download matches the corresponding repository file byte for byte', () => {
  const embedded = JSON.parse(html.match(/const downloads = (.*);\n/)[1]);
  const links = new Set([...html.matchAll(/download="([^"]+)"/g)].map(match => match[1]));
  const sources = ['ChemE-Fieldbook.html', 'docs/ChemE-Fieldbook-Storage-Challenge.pdf'];
  assert.equal(links.size, sources.length);
  for (const source of sources) {
    const name = source.split('/').at(-1);
    assert.ok(links.has(name));
    const original = readFileSync(join(root, source));
    assert.deepEqual(readFileSync(join(out, name)), original);
    assert.deepEqual(Buffer.from(embedded[name].data, 'base64'), original);
  }
});

test('links in the classroom activity and README open existing workbook sections', () => {
  const routes = new Set(Object.keys(require('..')));
  routes.add('challenge');
  for (const problem of require('../examples/practice.json')) routes.add('practice/' + problem.id);
  for (const file of ['README.md', 'docs/classroom.md']) {
    const text = readFileSync(join(root, file), 'utf8');
    const targets = [...text.matchAll(/\.chatgpt\.site\/#([^)]+)\)/g)].map(m => m[1]);
    assert.ok(targets.includes('practice/charge-time'));
    assert.ok(targets.includes('challenge'));
    for (const target of targets) assert.ok(routes.has(target), file + ' links to ' + target);
  }
  assert.ok(html.includes('href="#practice/charge-time"'));
});
