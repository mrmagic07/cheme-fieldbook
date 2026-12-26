import {mkdirSync, readFileSync, writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';

const root = fileURLToPath(new URL('../', import.meta.url));
const src = name => readFileSync(resolve(root, name));
const workbook = src('ChemE-Fieldbook.html');
const worksheet = src('docs/ChemE-Fieldbook-Storage-Challenge.pdf');
const files = {
  'ChemE-Fieldbook.html': {mime:'text/html', bytes:workbook},
  'ChemE-Fieldbook-Storage-Challenge.pdf': {mime:'application/pdf', bytes:worksheet}
};

// Keep the standalone workbook and classroom worksheet identical to upstream.
// Only the hosted edition needs local download controls and permalink tools.
const source = workbook.toString('utf8');
const adapt = (text, before, after) => {
  if (text.split(before).length !== 2) throw new Error('Expected one occurrence of ' + before);
  return text.replace(before, () => after);
};
const tweaks = src('site/hosted.css').toString('utf8');
const controls = src('site/hosted.js').toString('utf8');
let html = adapt(source,'</style>',tweaks+'</style>');
html = adapt(html, '<title>ChemE Fieldbook · Process calculations</title>', `<title>ChemE Fieldbook | Chemical engineering calculators and practice</title>
<meta name="description" content="Explore heat exchangers, thermal storage, pipe flow and distillation with four free calculators and eight worked problems. Download the workbook for offline use.">
<meta name="theme-color" content="#0e3434">
<meta property="og:title" content="ChemE Fieldbook">
<meta property="og:description" content="Try four chemical engineering calculators and eight practice problems. Check your answer, explore the assumptions and change the inputs.">
<meta property="og:type" content="website">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'%3E%3Crect width='40' height='40' rx='11' fill='%23b9f574'/%3E%3Cpath d='M9 12h22L9 28h22M9 20h22' stroke='%23103632' stroke-width='3' fill='none'/%3E%3C/svg%3E">`);
html = adapt(html,'<div class="toplinks">',`<div class="toplinks">
      <a class="source" href="ChemE-Fieldbook.html" download="ChemE-Fieldbook.html">Offline workbook</a>`);
html = adapt(html,'<span id="progress"',`<button id="copy-problem" class="outline"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-2 2m3 6a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l2-2"/></svg>Copy problem link</button>
      <span id="progress"`);
html = adapt(html,'<div class="practice-grid">',`<div id="copy-fallback" hidden><label>Copy this problem link<input id="permalink" type="text" readonly></label></div>
    <div class="practice-grid">`);
html = adapt(html,'<div class="feedback">',`<section class="teaching" aria-label="Classroom materials">
      <div class="lesson">
        <div class="lesson-tag">15-minute activity</div>
        <h2>Can a 72-hour store charge in 72 hours?</h2>
        <p>Make a prediction, then change the discharge efficiency to see how much heat you need to store.</p>
      </div>
      <div class="lesson-links">
        <a href="#practice/charge-time">Try the problem</a>
        <a href="ChemE-Fieldbook-Storage-Challenge.pdf" download="ChemE-Fieldbook-Storage-Challenge.pdf">Worksheet (PDF)</a>
        <a href="https://github.com/mrmagic07/cheme-fieldbook/blob/main/docs/classroom.md" target="_blank" rel="noopener noreferrer">Instructor key</a>
      </div>
  </section>
  <div class="feedback">`);
html = adapt(html,'<footer>Educational estimates only.',`<div class="mobile-files"><a href="ChemE-Fieldbook.html" download="ChemE-Fieldbook.html">Download offline workbook</a><a href="https://github.com/mrmagic07/cheme-fieldbook" rel="noopener noreferrer" target="_blank">GitHub source</a></div>
  <footer>Educational estimates only.`);
// In-page copies let students save the original files even after losing connectivity.
const embedded = Object.fromEntries(Object.entries(files).map(([name, file]) =>
  [name, {mime:file.mime, data:file.bytes.toString('base64')}]));
html = adapt(html,'</body>','<script>\n'+'const downloads = '+JSON.stringify(embedded)+';\n'+controls+'</script>\n</body>');
const output = process.argv[2] ? resolve(process.argv[2]) : resolve(root, 'dist');
mkdirSync(output, {recursive:true});
for (const [name, file] of Object.entries(files)) writeFileSync(resolve(output, name), file.bytes);
writeFileSync(resolve(output, 'index.html'), html);
