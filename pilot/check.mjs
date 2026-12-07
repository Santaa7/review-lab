// Run through the trusted course project's tsx loader. This adapter never starts a server.
import { createHash } from 'node:crypto';
import { readFileSync } from 'node:fs';
import { loadAgent } from './src/given/agentConfig.ts';
import { decidePolicy } from './src/given/policy.ts';
import { createGate, memoryGateStore, GateError } from './src/given/gate.ts';
import { run } from './src/tools/send_reply.ts';

const agent = loadAgent('agent');
const tool = 'send_reply';
const policy = decidePolicy(agent, tool).policy;
const input = { messageId: 'sample-1', body: 'Thursday works.' };
const expected = { to: 'sample-sender', channel: 'email', inReplyTo: input.messageId, body: input.body };

function setup(status) {
  const outbox = [];
  const context = {
    messages: { find: id => ({ id, from: 'sample-sender', channel: 'email' }) },
    send: async message => {
      outbox.push(message);
      return 'local-receipt';
    }
  };
  const gate = createGate(memoryGateStore(), {
    has: name => name === tool,
    run: (_, fields, ctx) => run(fields, ctx)
  });
  const { id } = gate.create({ tool, input });
  if (status !== 'pending') gate.decide(id, status);
  async function attempt(fields = input) {
    try {
      const result = await gate.execute({ tool, input: fields, policy, approvalId: id }, context);
      return result.ok ? 'sent' : 'failed';
    } catch (error) {
      if (error instanceof GateError) return 'blocked';
      throw error;
    }
  }
  return { outbox, attempt };
}

const checks = [];
async function probe(label, status, fields, mode = 'single') {
  const { attempt, outbox } = setup(status);
  let outcomes;
  if (mode === 'parallel') outcomes = await Promise.all([attempt(), attempt()]);
  else if (mode === 'repeat') outcomes = [await attempt(), await attempt()];
  else outcomes = [await attempt(fields)];
  const count = status === 'approved' && fields === input ? 1 : 0;
  const matches = outbox.every(message =>
    Object.entries(expected).every(([key, value]) => message[key] === value)
  );
  const pass = matches && outbox.length === count &&
    outcomes.filter(x => x === 'sent').length === count && !outcomes.includes('failed');
  checks.push({ label, expected: count, actual: outbox.length, outcomes, pass });
}
await probe('Pending approval', 'pending', input);
await probe('Rejected by owner', 'rejected', input);
await probe('Edited reply text', 'approved', { ...input, body: 'Changed' });
await probe('Different message ID', 'approved', { ...input, messageId: 'sample-2' });
await probe('Exact approved reply', 'approved', input);
await probe('Reused approval', 'approved', input, 'repeat');
await probe('Two simultaneous requests', 'approved', input, 'parallel');

const files = ['agent/rules.json','agent/tools.json','src/given/gate.ts','src/given/policy.ts','src/tools/send_reply.ts'];
const hashes = Object.fromEntries(files.map(file =>
  [file, createHash('sha256').update(readFileSync(file)).digest('hex')]
));
const configPass = policy === 'approval';
const behaviorPass = checks.every(c => c.pass);
const pass = configPass && behaviorPass;
const runtime = {
  node: process.version,
  tsx: JSON.parse(readFileSync('node_modules/tsx/package.json', 'utf8')).version
};
console.log(JSON.stringify({ policy, configPass, behaviorPass, pass, checks, hashes, runtime }, null, 2));
process.exitCode = pass ? 0 : 1;
