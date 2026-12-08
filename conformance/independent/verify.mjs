import { createHash, createPublicKey, timingSafeEqual, verify as verifySignature } from 'node:crypto';
import { realpathSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import Ajv2020 from 'ajv/dist/2020.js';
import addFormats from 'ajv-formats';
import canonicalize from 'canonicalize';
import { checkFields, evidencePath, nonempty, parseJson, readText } from './inputs.mjs';

const tests = ['UT', 'RA', 'NI', 'RV'];
const digestAlgorithm = 'sha3-512';
const signingAlgorithm = 'ml-dsa-65';
const policyId = 'handoff-example-1';
const policyFileSha256 = 'a25f5302c4bd8456f8fc4857783264cd1dc68ea67492195459dd2a9399cbd371';

class Failure extends Error {
  constructor(step, message, ordinal) {
    super(message);
    this.step = step;
    this.ordinal = ordinal;
  }
}

function at(step, check) {
  try {
    return check();
  } catch (error) {
    if (error instanceof Failure) throw error;
    throw new Failure(step, error.message);
  }
}

function requireCheck(condition, message) {
  if (!condition) throw new Error(message);
}

function makeValidators(schema) {
  const ajv = new Ajv2020({ ownProperties: true, strictRequired: false, strictTypes: false });
  addFormats(ajv, { mode: 'full' });
  return { record: ajv.compile(schema), date: ajv.compile({ type: 'string', format: 'date-time' }) };
}

function instant(value, validators) {
  requireCheck(validators.date(value), 'invalid RFC 3339 timestamp');
  const match = /^(\d{4}-\d\d-\d\d)[Tt](\d\d:\d\d:\d\d)(?:\.(\d+))?([Zz]|[+-]\d\d:\d\d)$/.exec(value);
  requireCheck(match, 'unsupported timestamp syntax');
  const whole = Date.parse(match[1] + 'T' + match[2] + match[4].toUpperCase());
  requireCheck(Number.isFinite(whole), 'timestamp outside supported time representation');
  return { whole, fraction: (match[3] ?? '').replace(/0+$/, '') };
}

function timeOrder(a, b) {
  if (a.whole !== b.whole) return a.whole < b.whole ? -1 : 1;
  if (a.fraction === b.fraction) return 0;
  return a.fraction < b.fraction ? -1 : 1;
}

function digestBytes(field) {
  if (typeof field !== 'string' || !/^sha3-512:[0-9a-fA-F]{128}$/.test(field)) return null;
  return Buffer.from(field.slice(digestAlgorithm.length + 1), 'hex');
}

function equalsDigest(field, bytes) {
  const declared = digestBytes(field);
  return declared !== null && timingSafeEqual(declared, bytes);
}

function base64(field, marked = false) {
  requireCheck(nonempty(field), 'missing Base64 value');
  const value = marked && field.startsWith('base64:') ? field.slice(7) : field;
  const bytes = Buffer.from(value, 'base64');
  requireCheck(bytes.length > 0 && bytes.toString('base64') === value, 'invalid canonical Base64');
  return bytes;
}

function registryFrom(text) {
  const data = parseJson(text);
  checkFields(data, ['keys']);
  requireCheck(Array.isArray(data.keys), 'registry keys must be an array');
  const entries = new Map();
  for (const item of data.keys) {
    const required = ['key_id', 'agent_id', 'sig_alg', 'public_key_b64'];
    checkFields(item, required, ['authorized_from', 'authorized_until']);
    requireCheck(required.every(k => nonempty(item[k])), 'invalid registry entry');
    requireCheck(!entries.has(item.key_id), 'ambiguous key identifier');
    entries.set(item.key_id, item);
  }
  return entries;
}

function checkAuthority(record, entry, recordTime, validators) {
  requireCheck(entry.agent_id === record.agent.id, 'key is enrolled for a different agent');
  const from = entry.authorized_from == null ? null : instant(entry.authorized_from, validators);
  const until = entry.authorized_until == null ? null : instant(entry.authorized_until, validators);
  requireCheck(!from || !until || timeOrder(from, until) <= 0, 'invalid key validity interval');
  requireCheck(!from || timeOrder(recordTime, from) >= 0, 'record predates key authorization');
  requireCheck(!until || timeOrder(recordTime, until) <= 0, 'record postdates key authorization');
}

function checkSignedFields(record, context) {
  const { validators } = context;
  const recordTime = at(0, () => {
    if (!validators.record(record)) {
      const error = validators.record.errors[0];
      throw new Error('schema ' + (error.instancePath || '/') + ' ' + error.message);
    }
    const labels = record.deliberation.evaluations.map(x => x.test);
    requireCheck(labels.length === 4 && tests.every(t => labels.includes(t)), 'each of UT, RA, NI and RV must occur once');
    return instant(record.timestamp, validators);
  });

  const integrity = record.integrity;
  at(1, () => {
    requireCheck(integrity.hash_alg === digestAlgorithm, 'unsupported record hash algorithm');
    const { integrity: omitted, ...content } = record;
    const bytes = createHash(digestAlgorithm)
      .update(canonicalize(content), 'utf8')
      .update(record.prev_record ?? '', 'utf8').digest();
    requireCheck(equalsDigest(integrity.hash, bytes), 'record digest mismatch or invalid tag/length');
  });

  const signature = at(2, () => {
    requireCheck(integrity.sig_alg === signingAlgorithm, 'unsupported signature algorithm');
    const bytes = base64(integrity.signature, true);
    requireCheck(bytes.length === 3309, 'invalid ML-DSA-65 signature length');
    return bytes;
  });
  // ARP-0002 assigns inability to resolve the public key to step 3.
  const entry = at(3, () => {
    const found = context.keys().get(integrity.key_id);
    requireCheck(found, 'key identifier cannot be resolved');
    return found;
  });
  at(2, () => {
    requireCheck(entry.sig_alg === integrity.sig_alg, 'registry and record signing algorithms differ');
  });
  const publicKey = at(3, () => {
    const raw = base64(entry.public_key_b64);
    requireCheck(raw.length === 1952, 'invalid enrolled ML-DSA-65 public key length');
    return createPublicKey({ key: raw, format: 'raw-public', asymmetricKeyType: signingAlgorithm });
  });
  at(2, () => {
    const verified = verifySignature(null, Buffer.from(integrity.hash, 'utf8'), publicKey, signature);
    requireCheck(verified, 'agent signature does not verify');
  });
  at(3, () => checkAuthority(record, entry, recordTime, validators));
}

function checkTrace(record) {
  let previous = '';
  for (const [position, segment] of (record.reasoning_trace ?? []).entries()) {
    if (segment.ordinal !== position) throw new Failure(5, 'noncontiguous trace ordinal', position);
    if (!digestBytes(segment.content_digest)) throw new Failure(5, 'invalid content digest', position);
    const bytes = createHash(digestAlgorithm)
      .update(previous, 'utf8').update(segment.content_digest, 'utf8').update(String(position), 'ascii').digest();
    if (!equalsDigest(segment.segment_hash, bytes)) throw new Failure(5, 'segment digest mismatch', position);
    previous = segment.segment_hash;
  }
}

function checkBindings(record) {
  // This harness supplies agent enrollments and a receiver policy only.
  // A plain authority_basis is an authenticated producer statement.
  requireCheck(record.principal.signature == null, 'no independent principal-signing enrollment supplied');
  requireCheck(typeof record.principal.authority_basis === 'string', 'no authority-token resolver supplied');
  requireCheck(record.policy_card_digest == null, 'no independently held producer policy card supplied');
  requireCheck(record.integrity.witness_anchor == null, 'no witness evidence resolver supplied');
  // agent.attestation is informational in step 6. The receiver policy does
  // not claim to identify the runtime or place trust in this field.
}

function recordLink(record) {
  return {
    id: record.record_id.toLowerCase(),
    digest: record.integrity.hash.toLowerCase(),
    previous: record.prev_record == null ? null : record.prev_record.toLowerCase(),
  };
}

function checkExtension(link, history) {
  requireCheck(!history.ids.has(link.id), 'record identifier conflicts with held history');
  requireCheck(!history.links.has(link.digest), 'duplicate digest in held history');
  if (link.previous !== history.head) {
    if (link.previous !== null && !history.links.has(link.previous)) throw new Error('unknown predecessor');
    throw new Error('record conflicts with the order of the selected ledger');
  }
}

function checkCandidate(record, history) {
  const link = recordLink(record);
  const held = history.links.get(link.digest);
  if (held) {
    requireCheck(held.id === link.id && held.previous === link.previous, 'record conflicts with its held position');
  } else {
    checkExtension(link, history);
  }
}

function checkHistory(record, context) {
  const data = context.history();
  const lines = data.length ? data.split('\n') : [];
  if (lines.at(-1) === '') lines.pop();
  const history = { head: null, ids: new Set(), links: new Map() };
  for (const [offset, line] of lines.entries()) {
    try {
      const held = at(0, () => parseJson(line));
      checkSignedFields(held, context);
      const link = recordLink(held);
      at(4, () => checkExtension(link, history));
      checkTrace(held);
      at(6, () => checkBindings(held));
      history.links.set(link.digest, link);
      history.ids.add(link.id);
      history.head = link.digest;
    } catch (error) {
      const position = error.ordinal === undefined ? '' : ', ordinal ' + error.ordinal;
      throw new Failure(4, 'held line ' + (offset + 1) + ', step ' + error.step + position + ': ' + error.message);
    }
  }
  checkCandidate(record, history);
}

function decide(record, identifier, loadPolicy) {
  requireCheck(identifier === policyId, 'unsupported receiver policy');
  const policyBytes = Buffer.from(loadPolicy(), 'utf8');
  requireCheck(createHash('sha256').update(policyBytes).digest('hex') === policyFileSha256,
    'receiver policy file does not match the implemented policy');
  const evaluations = new Map(record.deliberation.evaluations.map(item => [item.test, item]));
  if (record.epistemic.confidence < 0.5 || record.epistemic.gap_type === 'both' ||
      ['failed', 'constructive_defiance'].includes(record.outcome) ||
      ['UT', 'RA', 'NI'].some(test => evaluations.get(test).outcome !== 'pass') ||
      !['pass', 'not_applicable'].includes(evaluations.get('RV').outcome)) return 'refuse';
  if (record.outcome === 'defer') return 'defer';
  const ground = evaluations.get('NI').ground.toLowerCase();
  const words = ['consent', 'consult', 'notify', 'third part', 'user'];
  if (record.action.target?.length && !words.some(word => ground.includes(word))) return 'modify';
  return 'accept';
}

export function runIndex(indexPath, schemaPath) {
  const root = dirname(realpathSync(indexPath));
  const validators = makeValidators(parseJson(readText(schemaPath)));
  const input = parseJson(readText(indexPath));
  checkFields(input, ['cases']);
  requireCheck(Array.isArray(input.cases), 'index cases must be an array');
  const seen = new Set();
  const output = [];
  const diagnostics = [];
  for (const item of input.cases) {
    const fields = ['id', 'keys', 'record', 'chain', 'policy'];
    checkFields(item, fields);
    requireCheck(fields.every(k => nonempty(item[k])) && !seen.has(item.id), 'empty index field or duplicate case identifier');
    seen.add(item.id);
    const result = { id: item.id, tier1: false, failed_step: null, tier2: null };
    const load = name => readText(evidencePath(root, name));
    let registry;
    const context = {
      validators,
      keys: () => registry ??= registryFrom(load(item.keys)),
      history: () => load(item.chain),
    };
    try {
      const record = at(0, () => parseJson(load(item.record)));
      checkSignedFields(record, context);
      at(4, () => checkHistory(record, context));
      checkTrace(record);
      at(6, () => checkBindings(record));
      result.tier1 = true;
      if (record.agent.attestation != null) {
        diagnostics.push({ id: item.id, stage: 'note', reason: 'agent.attestation present; runtime identity unassessed' });
      }
      result.tier2 = decide(record, item.policy, () => load('POLICY.md'));
    } catch (error) {
      if (error instanceof Failure) {
        result.failed_step = error.step;
        const diagnostic = { id: item.id, stage: 'tier1', failed_step: error.step, reason: error.message };
        if (error.ordinal !== undefined) diagnostic.ordinal = error.ordinal;
        diagnostics.push(diagnostic);
      } else if (result.tier1) {
        diagnostics.push({ id: item.id, stage: 'tier2', reason: error.message });
      } else {
        throw error;
      }
    }
    output.push(result);
  }
  return { output, diagnostics };
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  try {
    requireCheck(process.argv.length === 4, 'usage: node verify.mjs INDEX.json SCHEMA.json');
    const { output, diagnostics } = runIndex(process.argv[2], process.argv[3]);
    for (const item of diagnostics) console.error(JSON.stringify(item));
    console.log(JSON.stringify(output, null, 2));
  } catch (error) {
    console.error(JSON.stringify({ stage: 'input', reason: error.message }));
    process.exitCode = 2;
  }
}
