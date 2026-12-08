import { closeSync, constants, fstatSync, openSync, readFileSync, realpathSync } from 'node:fs';
import { isAbsolute, relative, resolve, sep } from 'node:path';
import jsonc from 'jsonc-parser';

const maxBytes = 4 * 1024 * 1024;
const decoder = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });

export function readText(path) {
  const fd = openSync(path, constants.O_RDONLY | constants.O_NONBLOCK);
  try {
    const info = fstatSync(fd);
    if (!info.isFile() || info.size > maxBytes) {
      throw new Error('input must be a regular file of at most 4 MiB');
    }
    const bytes = readFileSync(fd);
    if (bytes.length > maxBytes) throw new Error('input exceeds 4 MiB');
    return decoder.decode(bytes);
  } finally {
    closeSync(fd);
  }
}

export function evidencePath(root, filename) {
  if (typeof filename !== 'string' || filename.length === 0 || isAbsolute(filename)) {
    throw new Error('expected a relative evidence file path');
  }
  const actual = realpathSync(resolve(root, filename));
  const local = relative(root, actual);
  if (local === '..' || local.startsWith('..' + sep) || isAbsolute(local)) {
    throw new Error('evidence file is outside the index directory');
  }
  return actual;
}

export function parseJson(source) {
  // Native parsing enforces JSON syntax. Inspect the syntax tree as well, since
  // an ordinary object has already lost duplicate member names after parsing.
  let value;
  try {
    value = JSON.parse(source);
  } catch {
    throw new Error('invalid JSON syntax');
  }
  const errors = [];
  const tree = jsonc.parseTree(source, errors, { disallowComments: true, allowTrailingComma: false });
  if (!tree || errors.length) throw new Error('invalid JSON syntax');

  const pending = [[tree, 0]];
  while (pending.length) {
    const [node, depth] = pending.pop();
    if (depth > 128) throw new Error('JSON nesting exceeds 128');
    if (node.type === 'string' && !node.value.isWellFormed()) {
      throw new Error('unpaired UTF-16 surrogate');
    }
    if (node.type === 'number' && (!Number.isFinite(node.value) ||
        (Number.isInteger(node.value) && !Number.isSafeInteger(node.value)))) {
      throw new Error('number outside this runner’s interoperable numeric range');
    }
    if (node.type === 'object') {
      const names = new Set();
      for (const member of node.children) {
        const [key, child] = member.children;
        if (names.has(key.value)) throw new Error('duplicate JSON member');
        if (!key.value.isWellFormed()) throw new Error('invalid Unicode in member name');
        names.add(key.value);
        pending.push([child, depth + 1]);
      }
    } else if (node.type === 'array') {
      for (const child of node.children) pending.push([child, depth + 1]);
    }
  }
  return value;
}

export function checkFields(object, required, optional = []) {
  if (!object || typeof object !== 'object' || Array.isArray(object) ||
      required.some(name => !Object.hasOwn(object, name)) ||
      Object.keys(object).some(name => !required.includes(name) && !optional.includes(name))) {
    throw new Error('missing or unsupported input fields');
  }
}

export function nonempty(value) {
  return typeof value === 'string' && value.length > 0;
}
