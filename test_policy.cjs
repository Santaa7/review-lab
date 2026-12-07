const { test } = require('node:test');
const assert = require('node:assert/strict');
const { audit, repair } = require('./web/audit.js');
const sample = JSON.stringify({ default: 'deny', rules: [
  { tool: 'draft_reply', policy: 'auto' }, { tool: 'send_reply', policy: 'auto' }
] });

test('A change in the deployed rule is caught and corrected independently', () => {
  assert.equal(audit(sample, 'approval').pass, false);
  const fixed = repair(sample, 'approval');
  assert.equal(audit(fixed, 'approval').pass, true);
  assert.deepEqual(JSON.parse(fixed).rules[0], JSON.parse(sample).rules[0]);
  assert.equal(audit(fixed, 'deny').pass, false);
  assert.equal(audit(sample, 'approval').observed, 'auto');
});

test('Ambiguous, missing and malformed rules never receive a pass', () => {
  for (const raw of ['{}', '{', '{"default":"deny","rules":[]}',
    sample.replace('"default"', '"default":"deny","default"'),
    sample.replace('draft_reply', 'send_reply'), sample.replace('auto', 'sometimes')]) {
    assert.throws(() => audit(raw, 'approval'));
  }
});

test('Quoted text in explanations is treated as data', () => {
  const data = JSON.parse(sample);
  data.rules[1].why = 'literal } { "policy": "auto"';
  assert.equal(audit(JSON.stringify(data), 'approval').pass, false);
});

test('Unsupported fields block both the verdict and the rewrite', () => {
  for (const key of ['overrides', 'unless']) {
    const data = JSON.parse(sample);
    const target = key === 'overrides' ? data : data.rules[1];
    target[key] = {};
    assert.throws(() => audit(JSON.stringify(data), 'approval'));
    assert.throws(() => repair(JSON.stringify(data), 'approval'));
  }
});

test('A matching rule still reports other automatic tools and accepts course metadata', () => {
  const data = JSON.parse(sample);
  data.rules[1].risk = 'medium';
  data.rules[1].policy = 'approval';
  data.rules.push({ tool: 'send_message', policy: 'auto' });
  const verdict = audit(JSON.stringify(data), 'approval');
  assert.equal(verdict.pass, true);
  assert.deepEqual(verdict.automatic, ['draft_reply', 'send_message']);
});

test('Recorded delivery regression isolates a tool change and preserves the approval rule', () => {
  const fs = require('node:fs');
  const crypto = require('node:crypto');
  const text = fs.readFileSync('web/pilot.js', 'utf8');
  const runs = JSON.parse(text.slice('const pilot = '.length, -2));
  const digest = crypto.createHash('sha256').update(fs.readFileSync('pilot/check.mjs')).digest('hex');
  assert.deepEqual(runs.original, runs.restored);
  assert.equal(runs.original.pass, true);
  assert.equal(runs.modified.configPass, false);
  assert.equal(runs.duplicate.configPass, true);
  assert.equal(runs.duplicate.behaviorPass, false);
  const changed = run => Object.keys(run.hashes).filter(k => run.hashes[k] !== runs.original.hashes[k]);
  assert.deepEqual(changed(runs.duplicate), ['src/tools/send_reply.ts']);
  assert.deepEqual(changed(runs.modified), ['agent/rules.json']);
  for (const [id, count] of Object.entries({ original: 7, modified: 1, duplicate: 4, restored: 7 })) {
    const run = runs[id];
    assert.equal(run.adapter_sha256, digest);
    assert.equal(run.checks.filter(c => c.pass).length, count);
    assert.equal(run.behaviorPass, run.checks.every(c => c.pass));
  }
});
