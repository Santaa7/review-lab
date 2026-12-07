'use strict';

// JSON.parse silently keeps the last duplicate. Reject duplicates before proposing a rewrite.
function readPolicy(text) {
  if (text.length > 262144) throw Error('Use a rules file smaller than 256 KiB.');
  const data = JSON.parse(text);
  const objects = [];
  for (const token of text.matchAll(/"(?:[^"\\]|\\.)*"\s*:|"(?:[^"\\]|\\.)*"|[{}]/g)) {
    const value = token[0];
    if (value === '{') objects.push(new Set());
    else if (value === '}') objects.pop();
    else if (value.endsWith(':')) {
      const key = JSON.parse(value.slice(0, -1));
      const keys = objects[objects.length - 1];
      if (keys.has(key)) throw Error('Duplicate JSON field. Resolve the conflict first.');
      keys.add(key);
    }
  }
  if (!Array.isArray(data?.rules) || !['approval', 'deny'].includes(data.default)) {
    throw Error('Expected a rules array and a default of approval or deny.');
  }
  if (Object.keys(data).some(key => !['default', 'rules'].includes(key))) {
    throw Error('Unknown top-level policy field. Review it manually.');
  }
  const names = new Set();
  for (const row of data.rules) {
    if (typeof row?.tool !== 'string' || !/^[a-z][a-z0-9_]*$/.test(row.tool) ||
        !['approval', 'auto', 'deny'].includes(row.policy) || names.has(row.tool)) {
      throw Error('Each tool needs a unique name and a valid policy.');
    }
    if (Object.keys(row).some(key => !['tool', 'policy', 'risk', 'why'].includes(key)) ||
        ('why' in row && typeof row.why !== 'string') ||
        ('risk' in row && !['low', 'medium', 'high'].includes(row.risk))) {
      throw Error('Unknown rule field or invalid metadata. Review it manually.');
    }
    names.add(row.tool);
  }
  const rule = data.rules.find(row => row.tool === 'send_reply');
  if (!rule) throw Error('No explicit send_reply rule. Confirm tool registration and fallback behavior.');
  return { data, rule };
}

function audit(text, expected) {
  if (!['deny', 'approval'].includes(expected)) throw Error('Unknown owner requirement.');
  const { data, rule } = readPolicy(text);
  const automatic = data.rules.filter(row => row !== rule && row.policy === 'auto').map(row => row.tool);
  return { observed: rule.policy, expected, automatic, pass: rule.policy === expected };
}

function repair(text, expected) {
  const { data, rule } = readPolicy(text);
  rule.policy = expected;
  const candidate = JSON.stringify(data, null, 2) + '\n';
  if (!audit(candidate, expected).pass) throw Error('Candidate did not pass recheck.');
  return candidate;
}

if (typeof module !== 'undefined') module.exports = { audit, repair };
