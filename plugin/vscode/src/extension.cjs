'use strict';
const vscode = require('vscode');
const {execFile} = require('child_process');
const cmds = require('./commands.cjs');

function run(channel, python, argv) {
  return new Promise(resolve => {
    execFile(python, argv, {maxBuffer: 16 * 1024 * 1024, timeout: 15 * 60 * 1000}, (error, stdout, stderr) => {
      if (stdout) channel.appendLine(stdout.trimEnd());
      if (stderr) channel.appendLine(stderr.trimEnd());
      channel.appendLine('exit ' + (error && typeof error.code === 'number' ? error.code : error ? 1 : 0));
      channel.show(true);
      resolve();
    });
  });
}

async function pickFile(title, filters) {
  const picked = await vscode.window.showOpenDialog({title, canSelectMany: false, filters});
  return picked && picked[0] ? picked[0].fsPath : undefined;
}

async function pickFolder(title) {
  const picked = await vscode.window.showOpenDialog({title, canSelectFiles: false, canSelectFolders: true, canSelectMany: false});
  return picked && picked[0] ? picked[0].fsPath : undefined;
}

function activate(context) {
  const channel = vscode.window.createOutputChannel('drbt');
  context.subscriptions.push(channel);
  const userSetting = key => vscode.workspace.getConfiguration('drbt').inspect(key)?.globalValue;
  const python = () => userSetting('pythonPath') || 'python3';
  const trusted = () => {
    if (!vscode.workspace.isTrusted) { vscode.window.showWarningMessage('drbt requires a trusted workspace.'); return false; }
    return true;
  };
  const runtimeRoot = () => userSetting('runtimeRoot');

  function dispatch(root, argv) {
    cmds.verifyRuntime(root);
    return run(channel, python(), argv);
  }

  async function publishFlow(root, dryPreflight) {
    const request = await pickFile('Select the immutable release request JSON', {JSON: ['json']});
    const artifact = request && await pickFile('Select the exact VSIX bound to the request', {VSIX: ['vsix']});
    const receiptDir = artifact && await pickFolder('Select a private receipt folder outside the DRBT runtime');
    if (!receiptDir) return;
    await dispatch(root, cmds.publishArgs({runtimeRoot: root, request, artifact, receiptDir, dryPreflight}));
  }

  const handlers = {
    publishDryRun: root => publishFlow(root, true),
    publish: root => publishFlow(root, false),
    releasePlan: async root => {
      const request = await pickFile('Select the release request JSON', {JSON: ['json']});
      const stateDir = request && await pickFolder('Select the release state folder (not modified by planning)');
      const output = stateDir && await vscode.window.showInputBox({title: 'Plan output path (same folder as the request)', value: request.replace(/\.json$/, '.plan.json')});
      if (output) await dispatch(root, cmds.planArgs({runtimeRoot: root, request, stateDir, output}));
    },
    prepareIndex: async root => {
      const manifest = await pickFile('Select the product index manifest', {JSON: ['json']});
      const outputDir = manifest && await pickFolder('Select an output folder');
      if (outputDir) await dispatch(root, cmds.indexArgs({runtimeRoot: root, manifest, outputDir}));
    },
    verifyPrivate: async root => {
      const artifact = await pickFile('Select the private package', undefined);
      const name = artifact && await vscode.window.showInputBox({title: 'Package name'});
      const version = name && await vscode.window.showInputBox({title: 'Package version'});
      if (version) await dispatch(root, cmds.verifyPrivateArgs({runtimeRoot: root, artifact, name, version}));
    },
  };
  for (const [id, fn] of Object.entries(handlers)) {
    const command = async () => {
      if (!trusted()) return;
      try {
        const root = runtimeRoot();
        cmds.verifyRuntime(root);
        await fn(root);
      } catch (error) {
        vscode.window.showErrorMessage('drbt: ' + error.message);
      }
    };
    context.subscriptions.push(vscode.commands.registerCommand('drbt.' + id, command));
  }
}

function deactivate() {}
module.exports = {activate, deactivate};
