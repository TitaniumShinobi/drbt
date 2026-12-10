'use strict';
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const path = require('path');
const cmds = require('../src/commands.cjs');
const pkg = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'package.json'), 'utf8'));

test('manifest identity reuses the LIFE Technology publisher and declares a free public beta', () => {
  assert.strictEqual(pkg.publisher, 'life-tech');
  assert.strictEqual(pkg.name, 'drbt');
  assert.match(pkg.version, /^\d+\.\d+\.\d+$/);
  assert.strictEqual(pkg.pricing, 'Free');
  assert.strictEqual(pkg.preview, true);
  assert.ok(pkg.engines.vscode);
  assert.ok(pkg.keywords.length >= 5 && pkg.keywords.length <= 30);
});

test('every contributed command has an activation event', () => {
  for (const c of pkg.contributes.commands) assert.ok(pkg.activationEvents.includes('onCommand:' + c.command), c.command);
});

const publishInput = {
  runtimeRoot: '/canonical runtime',
  request: '/release/request.json',
  artifact: '/release/exact.vsix',
  receiptDir: '/private/receipts',
};
const publishArgv = [
  '/canonical runtime/tools/scripts/drbt', 'release', 'publish', '--channel', 'vs-marketplace',
  '--release-request', '/release/request.json', '--artifact', '/release/exact.vsix',
  '--visibility', 'public', '--receipt-dir', '/private/receipts',
];

test('dry preflight adds only the canonical mode flag', () => {
  assert.deepStrictEqual(cmds.publishArgs({...publishInput, dryPreflight: true}),
    [...publishArgv, '--dry-preflight']);
});

test('publish passes the same exact request and leaves admission to the runtime', () => {
  assert.deepStrictEqual(cmds.publishArgs({...publishInput, dryPreflight: false}), publishArgv);
});

test('publish requires explicit mode and absolute paths', () => {
  assert.throws(() => cmds.publishArgs(publishInput), /Explicit preflight mode/);
  for (const key of Object.keys(publishInput)) {
    assert.throws(() => cmds.publishArgs({...publishInput, [key]: 'relative', dryPreflight: true}),
      /must be an absolute path/);
  }
});

test('canonical digest check rejects a changed runtime entry point', () => {
  const root = fs.mkdtempSync(path.join(require('node:os').tmpdir(), 'drbt-pin-'));
  try {
    const cli = cmds.cliPath(root);
    fs.mkdirSync(path.dirname(cli), {recursive: true});
    fs.writeFileSync(cli, 'changed fixture');
    assert.throws(() => cmds.verifyRuntime(root), /digest mismatch/);
  } finally {
    fs.rmSync(root, {recursive: true, force: true});
  }
});

test('other command builders', () => {
  assert.deepStrictEqual(cmds.planArgs({runtimeRoot: '/e', request: '/q.json', stateDir: '/s', output: '/o.json'}).slice(1),
    ['release', 'plan', '--request', '/q.json', '--state-dir', '/s', '--output', '/o.json']);
  assert.deepStrictEqual(cmds.indexArgs({runtimeRoot: '/e', manifest: '/m.json', outputDir: '/o'}).slice(1),
    ['prepare-index', '--manifest', '/m.json', '--output-dir', '/o']);
  assert.deepStrictEqual(cmds.verifyPrivateArgs({runtimeRoot: '/e', artifact: '/p.tgz', name: 'n', version: '1'}).slice(-4),
    ['--target', 'local-evaluation', '--visibility', 'private']);
});
