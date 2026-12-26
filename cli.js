#!/usr/bin/env node
'use strict';
const fs = require('node:fs');
const models = require('./lib/models');
const file = process.argv[2];
if (!file || process.argv.length !== 3) {
  console.error('Usage: node cli.js examples/cases.json  (use - for standard input)');
  process.exitCode = 2;
} else {
  try {
    const cases = JSON.parse(fs.readFileSync(file === '-' ? 0 : file, 'utf8'));
    if (!Array.isArray(cases) || !cases.length) throw new Error('Expected a nonempty JSON array.');
    const outputs = cases.map((entry, index) => {
      try {
        const {model, input} = entry;
        if (typeof model !== 'string' || !Object.hasOwn(models, model)) throw new Error('Unknown model.');
        return {model, input, output: models[model](input)};
      } catch (error) {
        throw new Error('Case ' + (index + 1) + ': ' + error.message);
      }
    });
    console.log(JSON.stringify(outputs, null, 2));
  } catch (error) {
    console.error(error.message);
    process.exitCode = 1;
  }
}
