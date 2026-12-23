'use strict';
// Pure run-spec builder (no vscode import) so it is unit-testable.
// The interpreter is bundled inside the extension at interpreter/xvn_lang,
// so Run works on a one-click install: only Python itself is required.
const path = require('path');
const fs = require('fs');

function bundledInterpreterDir(extensionPath) {
  return path.join(extensionPath, 'interpreter');
}
function hasBundledInterpreter(extensionPath) {
  return fs.existsSync(path.join(bundledInterpreterDir(extensionPath), 'xvn_lang', '__main__.py'));
}

// mode: 'run' | 'vm' | 'check' | 'lint' | 'repl'
// opts: { extensionPath, pythonPath, useBundledInterpreter, interpreterPath, command, file }
function buildRunSpec(mode, opts) {
  const pythonPath = (opts.pythonPath || 'python3').trim() || 'python3';
  const sub = mode === 'run' ? [] : [mode];
  const fileArgs = opts.file ? [opts.file] : [];

  // Explicit interpreter override wins: a directory containing xvn_lang/.
  if (opts.interpreterPath && opts.interpreterPath.trim()) {
    return {
      command: pythonPath,
      args: ['-m', 'xvn_lang', ...sub, ...fileArgs],
      env: { PYTHONPATH: opts.interpreterPath.trim() },
      bundled: false,
    };
  }
  if (opts.useBundledInterpreter !== false && hasBundledInterpreter(opts.extensionPath)) {
    return {
      command: pythonPath,
      args: ['-m', 'xvn_lang', ...sub, ...fileArgs],
      env: { PYTHONPATH: bundledInterpreterDir(opts.extensionPath) },
      bundled: true,
    };
  }
  // Legacy fallback: an installed `xvn` CLI on PATH.
  return {
    command: (opts.command || 'xvn').trim() || 'xvn',
    args: [...sub, ...fileArgs],
    env: {},
    bundled: false,
  };
}

module.exports = { buildRunSpec, bundledInterpreterDir, hasBundledInterpreter };
