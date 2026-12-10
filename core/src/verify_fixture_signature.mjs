// Bounded synthetic fixture signatures only; never fetches keys or credentials.
import { readFileSync } from 'node:fs';
import { verify } from 'node:crypto';
try {
  const input = readFileSync(0);
  if (input.length > 65536) throw new Error();
  const { envelope, public_key } = JSON.parse(input);
  const ordered = value => Array.isArray(value) ? value.map(ordered) : value && typeof value === 'object'
    ? Object.fromEntries(Object.keys(value).sort().map(k => [k, ordered(value[k])])) : value;
  const bytes = Buffer.from(JSON.stringify(ordered(envelope.payload)) + '\n');
  if (!verify(null, bytes, public_key, Buffer.from(envelope.signature, 'base64'))) throw new Error();
  process.stdout.write('VERIFIED\n');
} catch { process.exitCode = 2; }
