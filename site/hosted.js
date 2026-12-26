const copyButton = el('copy-problem');
const labelNode = copyButton.lastChild;
const fallback = el('copy-fallback');
let resetLabel;
function clearShare() {
  clearTimeout(resetLabel);
  labelNode.nodeValue = 'Copy problem link';
  fallback.hidden = true;
}
copyButton.addEventListener('click',async()=>{
  if (!currentProblem) return;
  const id = currentProblem.id;
  const link = location.origin + '/#practice/' + id;
  clearShare();
  try {
    await navigator.clipboard.writeText(link);
    if (currentProblem.id !== id) return;
    labelNode.nodeValue = 'Link copied';
    resetLabel = setTimeout(clearShare,2500);
  } catch {
    if (currentProblem.id !== id) return;
    fallback.hidden = false;
    el('permalink').value = link;
    el('permalink').select();
  }
});
window.addEventListener('hashchange',()=>{
  clearShare();
  const focus = !el('challenge').hidden ? el('quiz-heading') : el('practice').hidden ? el('title') : el('problem-title');
  focus.tabIndex = -1;
  focus.focus({preventScroll:true});
});

// Use real links as a fallback if object URLs are unavailable.
for (const link of document.querySelectorAll('a[download]')) {
  const file = downloads[link.download];
  if (!file || !URL.createObjectURL) continue;
  link.addEventListener('click', event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    const bytes = Uint8Array.from(atob(file.data), character => character.charCodeAt(0));
    const save = document.createElement('a');
    save.href = URL.createObjectURL(new Blob([bytes], {type:file.mime}));
    save.download = link.download;
    event.preventDefault();
    save.click();
    setTimeout(() => URL.revokeObjectURL(save.href), 30000);
  });
}
document.querySelector('.lesson-links a').addEventListener('click', event => {
  if (location.hash !== event.currentTarget.hash) return;
  event.preventDefault();
  el('problem-title').tabIndex = -1;
  el('problem-title').focus();
  window.scrollTo(0,0);
});
