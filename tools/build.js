'use strict';
const fs = require('node:fs');
const path = require('node:path');
const root = path.resolve(__dirname, '..');
const read = name => fs.readFileSync(path.join(root, name), 'utf8').trimEnd();
const parts = {
  LICENSE:read('LICENSE'),
  CSS:read('workbook/style.css'),
  MODELS:read('lib/models.js'),
  EXAMPLES:JSON.stringify(JSON.parse(read('examples/cases.json'))),
  PRACTICE:JSON.stringify(JSON.parse(read('examples/practice.json'))).replaceAll('<', '\\u003c'),
  QUESTIONS:JSON.stringify(JSON.parse(read('examples/challenge.json'))).replaceAll('<', '\\u003c'),
  CHALLENGE:read('workbook/challenge.js'),
  VERSION:JSON.parse(read('package.json')).version,
  CLIENT:read('workbook/client.js')
};
const html = read('workbook/template.html').replace(/\{\{(\w+)\}\}/g, (_, key) => {
  if (!(key in parts)) throw new Error('Unknown part ' + key);
  return parts[key];
});
fs.writeFileSync(path.join(root, 'ChemE-Fieldbook.html'), html + '\n');
