'use strict';
const choiceHistory = [];
let step = 0;
const sourceProblem = q => problems.find(p => p.id === q.source);
const questionName = q => screens[sourceProblem(q).model].name;
const textElement = (tag, value) => {
  const node = document.createElement(tag);
  node.textContent = value;
  return node;
};

function showChallenge() {
  const finished = step === questions.length;
  el('quiz-card').hidden = finished;
  el('quiz-finish').hidden = !finished;
  const correct = questions.map((q,i) => choiceHistory[i] === q.correct);
  el('quiz-topics').replaceChildren(...questions.map((q,i) => {
    const row = textElement('li', questionName(q));
    const status = i < choiceHistory.length ? (correct[i] ? 'Correct' : 'Review') :
      (i === step ? 'Now' : '');
    row.append(textElement('span',status));
    if (i === step) row.setAttribute('aria-current','step');
    return row;
  }));
  if (finished) {
    el('quiz-score').textContent = correct.filter(Boolean).length + ' of ' + questions.length + ' correct';
    el('quiz-review').replaceChildren(...questions.map((q,i) => {
      const row = document.createElement('div');
      const link = textElement('a',q.title);
      link.href = '#practice/' + q.source;
      row.append(link, textElement('p',(correct[i] ? 'Correct' : 'Review') + ' · ' + q.options[q.correct]),
        textElement('p',q.experiment));
      return row;
    }));
    return;
  }
  const q = questions[step];
  const picked = choiceHistory[step];
  const answered = picked !== undefined;
  el('quiz-topic').textContent = questionName(q);
  el('quiz-count').textContent = 'Question ' + (step + 1) + ' of ' + questions.length;
  el('quiz-meter').replaceChildren(...questions.map((_,i) => {
    const bar = document.createElement('span');
    if (i <= step) bar.className = 'filled';
    return bar;
  }));
  el('quiz-title').textContent = q.title;
  el('quiz-prompt').textContent = q.question;
  for (const key of ['variable','from','to']) el('quiz-' + key).textContent = q[key];
  el('quiz-choices').replaceChildren(...q.options.map((label,i) => {
    const button = document.createElement('button');
    button.append(textElement('span','ABCD'[i]), document.createTextNode(label));
    if (answered) {
      button.disabled = true;
      if (i === picked) {
        button.firstChild.textContent = i === q.correct ? '✓' : '×';
        button.setAttribute('aria-label',label + (correct[step] ? ', your answer, correct' : ', your answer, incorrect'));
      }
      if (i === q.correct) button.className = 'right';
      if (i === picked && !correct[step]) button.className = 'wrong';
    } else button.addEventListener('click', () => {
      if (step !== choiceHistory.length) return;
      choiceHistory.push(i);
      showChallenge();
      el('quiz-next').focus({preventScroll:true});
      el('quiz-next').scrollIntoView({block:'nearest'});
    });
    return button;
  }));
  const reveal = el('quiz-reveal');
  reveal.replaceChildren();
  if (answered) {
    reveal.classList.toggle('right',correct[step]);
    reveal.append(textElement('strong', (correct[step] ? 'Correct' : 'Answer') + ' · ' + q.options[q.correct]),
      textElement('p',q.why), textElement('b',q.quantity + ' · ' + q.values.map(v => v + (q.unit === '%' ? '' : ' ') + q.unit).join(' → ')));
  }
  el('quiz-next').hidden = !answered;
  el('quiz-next').textContent = step + 1 === questions.length ? 'See results' : 'Next question';
}
function advanceQuiz(index) {
  el('quiz-copy-status').textContent = '';
  toggleNote(false);
  step = index;
  showChallenge();
  const focus = step === questions.length ? 'quiz-score' : 'quiz-title';
  el(focus).focus({preventScroll:true});
  el('challenge').scrollIntoView({block:'start'});
}
el('quiz-next').addEventListener('click',() => {
  if (step < choiceHistory.length) advanceQuiz(step + 1);
});
el('quiz-again').addEventListener('click',() => {
  choiceHistory.length = 0;
  advanceQuiz(0);
});
el('start-quiz').addEventListener('click',() => navigate('challenge'));
el('copy-quiz').addEventListener('click',async() => {
  const url = 'https://cheme-fieldbook.ruddycourt32.chatgpt.site/#challenge';
  try {
    await navigator.clipboard.writeText(url);
    el('quiz-copy-status').textContent = 'Challenge link copied. Answers and scores stay here.';
  } catch {
    el('quiz-copy-status').replaceChildren(textElement('a',url));
    el('quiz-copy-status').firstChild.href = url;
  }
});

// Capture a label when the note is started. Never include fields, answers,
// scores, arbitrary URL parameters or contact information from the page.
function topicLabel() {
  if (!el('challenge').hidden) return step === questions.length ?
    'Four predictions' : 'Four predictions · ' + questions[step].title;
  return el('practice').hidden ? screens[active].name : currentProblem.title;
}
function toggleNote(open) {
  el('feedback-form').hidden = !open;
  el('feedback-toggle').setAttribute('aria-expanded',String(open));
  el('feedback-toggle').textContent = open ? 'Hide note' : 'Write a note';
  if (!open) return;
  if (!el('feedback-text').value.trim()) {
    const version = document.querySelector('footer span').textContent;
    el('feedback-topic').textContent = 'ChemE Fieldbook ' + version + ' · ' + topicLabel();
  }
  el('feedback-text').focus();
}
el('feedback-toggle').addEventListener('click',() => toggleNote(el('feedback-form').hidden));
el('quiz-feedback').addEventListener('click',() => toggleNote(true));
function resetCopy() {
  el('feedback-status').textContent = '';
  el('fallback-label').hidden = true;
  el('fallback-note').value = '';
  el('copy-feedback').disabled = !el('feedback-text').value.trim();
}
el('feedback-text').addEventListener('input',resetCopy);
el('clear-feedback').addEventListener('click',()=>{
  el('feedback-text').value = '';
  resetCopy();
  toggleNote(true);
});
el('copy-feedback').addEventListener('click',async()=>{
  const note = el('feedback-text').value.trim();
  if (!note) return;
  const message = el('feedback-topic').textContent + '\n' + note;
  try {
    await navigator.clipboard.writeText(message);
    if (el('feedback-text').value.trim() !== note) return;
    el('feedback-status').textContent = 'Copied. Paste it into the chat where you received the link.';
  } catch {
    if (el('feedback-text').value.trim() !== note) return;
    el('fallback-label').hidden = false;
    el('fallback-note').value = message;
    el('fallback-note').select();
  }
});
window.addEventListener('hashchange',()=>{
  el('quiz-copy-status').textContent = '';
  toggleNote(false);
});
route();
