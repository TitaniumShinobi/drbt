'use strict';
const {execFileSync} = require('node:child_process');
const {cliPath, verifyRuntime} = require('../src/commands.cjs');

const root = process.env.DRBT_CANONICAL_ROOT;
verifyRuntime(root);
console.log('Verified canonical DRBT runtime digests');

// Package construction precedes admission. Check an admitted runtime on demand
// using the same verifier that gates the runtime's dry and live release paths.
if (process.argv.includes('--verify-admission')) {
  execFileSync('python3', ['-B', '-c',
    'import runpy, sys; runpy.run_path(sys.argv[1])["verify_marketplace_admission"]()',
    cliPath(root)], {stdio: 'inherit'});
  console.log('Verified detached Marketplace admission signature');
}
