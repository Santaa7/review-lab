'use strict';

const byId = id => document.getElementById(id);
const names = { original: 'Original', modified: 'Changed rule', duplicate: 'Duplicate delivery', restored: 'Restored' };
let stage = 'original';
let selected = 0;
let failuresOnly = false;
let candidate = '';
let uploadVersion = 0;

function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

function download(file, text) {
  const link = document.createElement('a');
  link.href = URL.createObjectURL(new Blob([text], { type: 'application/json' }));
  link.download = file;
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 2000);
}

function showRun(key) {
  stage = key;
  selected = key === 'duplicate' ? 4 : 0;
  failuresOnly = false;
  byId('stages').replaceChildren();
  for (const [id, name] of Object.entries(names)) {
    const record = pilot[id];
    const card = element('button', name);
    const count = record.checks.filter(row => row.pass).length;
    card.append(element('strong', count + ' / ' + record.checks.length + ' passed', record.pass ? 'good' : 'bad'),
      element('small', 'send_reply · ' + record.policy));
    card.setAttribute('aria-pressed', id === key);
    card.onclick = () => showRun(id);
    byId('stages').append(card);
  }
  const run = pilot[key];
  byId('snippet').textContent = '"tool": "send_reply",\n"policy": "' + run.policy + '"';
  byId('hash').textContent = 'Node ' + run.runtime.node + ' · tsx ' + run.runtime.tsx +
    '\nAdapter SHA-256 · ' + run.adapter_sha256 + '\nSource SHA-256\n' + Object.entries(run.hashes)
    .map(([file, hash]) => file + '\n' + hash).join('\n');
  byId('explain').textContent = {
    original: 'The owner requires approval. The gate checks the saved tool and inputs before calling the reply function.',
    modified: 'The test copy allowed automatic replies. Restoring approval brings the owner back into the decision.',
    duplicate: 'The rule still requires approval. In this test copy, one successful tool call writes two replies to the mock outbox. The configuration check alone passes.',
    restored: 'The original rule and reply tool were restored and tested again. The approved reply still went through exactly once.'
  }[key];
  byId('next').textContent = { original: 'See changed rule →', modified: 'See duplicate delivery →', duplicate: 'See restored run →', restored: 'Check a policy →' }[key];
  byId('filter').disabled = run.behaviorPass;
  drawRows();
}

function drawRows() {
  const run = pilot[stage];
  const visible = run.checks.filter(row => !failuresOnly || !row.pass);
  if (!visible.includes(run.checks[selected])) selected = run.checks.indexOf(visible[0]);
  byId('filter').setAttribute('aria-pressed', failuresOnly);
  byId('rows').replaceChildren();
  for (const row of visible) {
    const index = run.checks.indexOf(row);
    const tr = document.createElement('tr');
    const button = element('button', row.label);
    button.setAttribute('aria-pressed', selected === index);
    button.onclick = () => {
      selected = index;
      drawRows();
      byId('rows').querySelector('[aria-pressed=true]').focus({ preventScroll: true });
    };
    if (selected === index) tr.className = 'selected';
    tr.insertCell().append(button);
    tr.insertCell().textContent = row.expected;
    tr.insertCell().textContent = row.actual;
    tr.insertCell().append(element('span', row.pass ? 'Pass' : 'Fail', row.pass ? 'good' : 'bad'));
    byId('rows').append(tr);
  }
  const row = run.checks[selected];
  byId('case').textContent = row.label;
  byId('detail').replaceChildren(
    element('div', 'Expected ' + row.expected + ' · Recorded ' + row.actual, row.pass ? 'good' : 'bad'),
    element('p', 'Tool results · ' + row.outcomes.join(' → ')),
    element('div', 'Configuration · ' + (run.configPass ? 'Pass' : 'Fail') +
      ' / Behavior · ' + (run.behaviorPass ? 'Pass' : 'Fail'), 'muted'),
    element('div', 'Course check t06 · ' + (run.course ? 'Passed' : 'Failed'), 'muted')
  );
}

function switchView(file) {
  byId('run').hidden = file;
  byId('file').hidden = !file;
  byId('runTab').setAttribute('aria-pressed', !file);
  byId('fileTab').setAttribute('aria-pressed', file);
  window.scrollTo(0, 0);
}

function reset(message = 'Ready to check the current file.') {
  candidate = '';
  byId('verdict').className = '';
  byId('verdict').textContent = message;
  byId('fix').hidden = byId('download').hidden = true;
  byId('preview').hidden = true;
  byId('preview').textContent = '';
}

function loadSample() {
  uploadVersion++;
  byId('upload').value = '';
  byId('source').value = JSON.stringify({ default: 'deny', rules: [
    { tool: 'draft_reply', policy: 'auto' },
    { tool: 'send_reply', policy: 'auto' }
  ] }, null, 2);
  reset('Simplified example loaded. Check the send rule against your expectation.');
}

function automaticNote(result) {
  return '\n\nOther automatic tools · ' + (result.automatic.join(', ') || 'None');
}

byId('check').onclick = () => {
  reset();
  try {
    const result = audit(byId('source').value, byId('expected').value);
    byId('verdict').className = result.pass ? 'good' : 'bad';
    byId('verdict').textContent = (result.pass ? 'send_reply rule matches' : 'send_reply rule mismatch') +
      '\n\nExpected · ' + result.expected + '\nConfigured · ' + result.observed + automaticNote(result);
    byId('fix').hidden = result.pass;
  } catch (error) {
    reset('Needs review · ' + error.message);
  }
};
byId('fix').onclick = () => {
  const expected = byId('expected').value;
  try {
    const before = audit(byId('source').value, expected);
    candidate = repair(byId('source').value, expected);
    byId('verdict').textContent = 'Candidate passed the configuration check.\n\nsend_reply · ' +
      before.observed + ' → ' + expected + automaticNote(before) + '\n\nReview the candidate before replacing your file.';
    byId('verdict').className = 'good';
    byId('fix').hidden = true;
    byId('download').hidden = false;
    byId('preview').textContent = candidate;
    byId('preview').hidden = false;
  } catch (error) {
    reset('Needs review · ' + error.message);
  }
};
byId('download').onclick = () => download('rules.candidate.json', candidate);
byId('source').oninput = () => {
  uploadVersion++;
  byId('upload').value = '';
  reset();
};
byId('expected').onchange = () => reset();
byId('sample').onclick = loadSample;
byId('upload').onchange = async event => {
  const file = event.target.files[0];
  if (!file) return;
  const version = ++uploadVersion;
  byId('source').value = '';
  reset('Reading local file…');
  if (file.size > 262144) return reset('File exceeds 256 KiB.');
  try {
    const text = await file.text();
    if (version !== uploadVersion) return;
    byId('source').value = text;
    reset();
  } catch {
    if (version === uploadVersion) reset('Could not read file.');
  }
};
byId('runTab').onclick = () => switchView(false);
byId('fileTab').onclick = () => switchView(true);
byId('next').onclick = () => {
  const stages = Object.keys(names);
  const next = stages[stages.indexOf(stage) + 1];
  if (next) showRun(next);
  else switchView(true);
};
byId('export').onclick = () => download('ralphie-evidence.json', JSON.stringify(pilot, null, 2));
byId('filter').onclick = () => {
  failuresOnly = !failuresOnly;
  drawRows();
};
loadSample();
showRun(stage);
