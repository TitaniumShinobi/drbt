'use strict';
// Pure argv builders for the bundled drbt CLI. No shell is used; every value is a separate argv entry.
const path = require('path');
const fs = require('node:fs');
const {createHash} = require('node:crypto');
const pins = require('./runtime-sha256.json');

function cliPath(runtimeRoot) {
  return path.join(requireAbs(runtimeRoot, 'DRBT runtime root'), 'tools', 'scripts', 'drbt');
}

function verifyRuntime(runtimeRoot) {
  cliPath(runtimeRoot);
  for (const [file, expected] of Object.entries(pins)) {
    const data = fs.readFileSync(path.join(runtimeRoot, file));
    if (createHash('sha256').update(data).digest('hex') !== expected) {
      throw new Error('Canonical DRBT runtime digest mismatch for ' + file);
    }
  }
}

function requireAbs(value, label) {
  if (typeof value !== 'string' || !path.isAbsolute(value)) throw new Error(label + ' must be an absolute path');
  return value;
}

function publishArgs({runtimeRoot, request, artifact, receiptDir, dryPreflight}) {
  if (typeof dryPreflight !== 'boolean') throw new Error('Explicit preflight mode required');
  const argv = [cliPath(runtimeRoot), 'release', 'publish', '--channel', 'vs-marketplace',
    '--release-request', requireAbs(request, 'immutable release request'),
    '--artifact', requireAbs(artifact, 'artifact'), '--visibility', 'public',
    '--receipt-dir', requireAbs(receiptDir, 'receipt folder')];
  if (dryPreflight) argv.push('--dry-preflight');
  return argv;
}

function planArgs({runtimeRoot, request, stateDir, output}) {
  return [cliPath(runtimeRoot), 'release', 'plan', '--request', requireAbs(request, 'request'),
    '--state-dir', requireAbs(stateDir, 'state folder'), '--output', requireAbs(output, 'output')];
}

function indexArgs({runtimeRoot, manifest, outputDir}) {
  return [cliPath(runtimeRoot), 'prepare-index', '--manifest', requireAbs(manifest, 'manifest'),
    '--output-dir', requireAbs(outputDir, 'output folder')];
}

function verifyPrivateArgs({runtimeRoot, artifact, name, version}) {
  return [cliPath(runtimeRoot), 'verify-private', '--artifact', requireAbs(artifact, 'artifact'),
    '--name', String(name), '--version', String(version), '--target', 'local-evaluation', '--visibility', 'private'];
}

module.exports = {cliPath, verifyRuntime, publishArgs, planArgs, indexArgs, verifyPrivateArgs};
