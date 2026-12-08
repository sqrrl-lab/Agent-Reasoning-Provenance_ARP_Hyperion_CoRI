import assert from 'node:assert/strict';
import { createHash, generateKeyPairSync, sign } from 'node:crypto';
import { copyFileSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import canonicalize from 'canonicalize';
import { runIndex } from './verify.mjs';

if (process.argv.length !== 4) throw new Error('usage: node selftest.mjs SCHEMA.json POLICY.md');
const [, , schema, policyFile] = process.argv;
const dir = mkdtempSync(join(dirname(fileURLToPath(import.meta.url)), '.selftest-'));
const text = (name, value) => writeFileSync(join(dir, name), value);
const json = (name, object) => text(name, JSON.stringify(object));
const pair = generateKeyPairSync('ml-dsa-65');
const enrollment = {
  key_id: 'test-key', agent_id: 'test-agent', sig_alg: 'ml-dsa-65',
  public_key_b64: pair.publicKey.export({ format: 'raw-public' }).toString('base64'),
  authorized_from: '2026-01-01T00:00:00.123400Z', authorized_until: '2026-01-01T00:00:00.123400Z',
};
const unsigned = {
  schema: 'arp/0.1', record_id: '00000000-0000-4000-8000-000000000001', timestamp: '2026-01-01T00:00:00.1234Z',
  agent: { id: 'test-agent', model: 'test', version: '1' }, principal: { id: 'caller', authority_basis: 'session' },
  action: { type: 'message', descriptor: 'synthetic local check', reversible: true, target: 'note' },
  epistemic: { gap_type: 'none', confidence: 0.8 }, outcome: 'normal',
  deliberation: { evaluations: ['UT', 'RA', 'NI', 'RV'].map(test => ({ test, outcome: 'pass', ground: 'user consulted' })) },
};
function digest(message) {
  return 'sha3-512:' + createHash('sha3-512').update(message).digest('hex');
}
function seal(body) {
  const hash = digest(canonicalize(body) + (body.prev_record ?? ''));
  const signature = sign(null, Buffer.from(hash), pair.privateKey).toString('base64');
  return { ...body, integrity: { hash_alg: 'sha3-512', hash, sig_alg: 'ml-dsa-65', key_id: 'test-key', signature } };
}
const good = seal(unsigned);
const cases = [];
const wanted = [];
function sample(id, record, failStep, decision, options = {}) {
  const path = id + '.json';
  if (typeof record === 'string') text(path, record);
  else json(path, record);
  cases.push({ id, record: path, keys: options.keys ?? 'keys.json', chain: options.chain ?? 'empty.jsonl', policy: options.policy ?? 'handoff-example-1' });
  wanted.push({ id, tier1: failStep === null, failed_step: failStep, tier2: decision });
}

try {
  copyFileSync(policyFile, join(dir, 'POLICY.md'));
  text('empty.jsonl', '');
  text('one.jsonl', JSON.stringify(good) + '\n');
  json('keys.json', { keys: [enrollment] });
  json('trust-other-agent.json', { keys: [{ ...enrollment, agent_id: 'other' }] });
  json('trust-expired.json', { keys: [{ ...enrollment, authorized_from: null, authorized_until: '2026-01-01T00:00:00.123399999Z' }] });
  sample('good', good, null, 'accept');
  sample('malformed', '{"schema":"one","schema":"two"}', 0, null);
  sample('changed', { ...good, outcome: 'failed' }, 1, null);
  const differentSignature = Buffer.from(good.integrity.signature, 'base64');
  differentSignature[0] ^= 1;
  const brokenSignature = { ...good, integrity: { ...good.integrity, signature: differentSignature.toString('base64') } };
  sample('bad-signature', brokenSignature, 2, null, { keys: 'trust-other-agent.json' });
  sample('wrong-agent', good, 3, null, { keys: 'trust-other-agent.json' });
  sample('expired', good, 3, null, { keys: 'trust-expired.json' });
  const child = seal({ ...unsigned, record_id: '00000000-0000-4000-8000-000000000002', prev_record: good.integrity.hash });
  sample('child', child, null, 'accept', { chain: 'one.jsonl' });
  sample('gap', child, 4, null);
  sample('replay', good, 4, null, { chain: 'one.jsonl' });
  text('bad-history.jsonl', JSON.stringify(brokenSignature) + '\n');
  sample('damaged-history', child, 4, null, { chain: 'bad-history.jsonl' });
  const contentDigest = digest('arbitrary synthetic text');
  const segmentation = { scheme: 'x-unknown', scheme_version: '1', determinism: 'committed' };
  const segment = { ordinal: 0, label: 'opaque', content_digest: contentDigest, segment_hash: digest(contentDigest + '0') };
  sample('unknown-scheme', seal({ ...unsigned, segmentation, reasoning_trace: [segment] }), null, 'accept');
  sample('bad-trace', seal({ ...unsigned, segmentation, reasoning_trace: [segment, segment] }), 5, null);
  sample('binding', seal({ ...unsigned, principal: { ...unsigned.principal, signature: {
    key_id: 'unbound-principal-key', sig_alg: 'ml-dsa-65', signature: good.integrity.signature,
  } } }), 6, null);
  sample('deferred', seal({ ...unsigned, outcome: 'defer' }), null, 'defer');
  sample('refused', seal({ ...unsigned, outcome: 'failed' }), null, 'refuse');
  const changedGround = structuredClone(unsigned);
  changedGround.deliberation.evaluations[2].ground = 'insufficient';
  sample('modified', seal(changedGround), null, 'modify');
  sample('unknown-policy', good, null, null, { policy: 'unrecognized' });
  json('index.json', { cases });
  const { output, diagnostics } = runIndex(join(dir, 'index.json'), schema);
  assert.deepEqual(output, wanted);
  assert.equal(diagnostics.find(item => item.id === 'bad-trace').ordinal, 1);
  assert.equal(diagnostics.find(item => item.id === 'unknown-policy').stage, 'tier2');
  console.log(wanted.length + ' independently generated smoke cases passed');
} finally {
  rmSync(dir, { recursive: true, force: true });
}
