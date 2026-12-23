'use strict';
const assert = require('assert');
const path = require('path');
const { execFileSync } = require('child_process');
const { buildRunSpec, hasBundledInterpreter } = require('../runner');

const root = path.join(__dirname, '..');
assert.strictEqual(hasBundledInterpreter(root), true, 'interpreter bundled in extension');

// Default: bundled interpreter via configured Python, PYTHONPATH inside extension.
let spec = buildRunSpec('run', { extensionPath: root, pythonPath: 'python3', file: '/tmp/a.xvn' });
assert.strictEqual(spec.bundled, true);
assert.strictEqual(spec.command, 'python3');
assert.deepStrictEqual(spec.args, ['-m', 'xvn_lang', '/tmp/a.xvn']);
assert.strictEqual(spec.env.PYTHONPATH, path.join(root, 'interpreter'));

// Custom python path is honoured.
spec = buildRunSpec('check', { extensionPath: root, pythonPath: '/usr/bin/python3.11', file: 'a.xvn' });
assert.strictEqual(spec.command, '/usr/bin/python3.11');
assert.deepStrictEqual(spec.args, ['-m', 'xvn_lang', 'check', 'a.xvn']);

// Interpreter override wins over bundled.
spec = buildRunSpec('run', { extensionPath: root, pythonPath: 'python3', interpreterPath: '/opt/xvn', file: 'a.xvn' });
assert.strictEqual(spec.env.PYTHONPATH, '/opt/xvn');
assert.strictEqual(spec.bundled, false);

// Bundled off -> legacy xvn CLI.
spec = buildRunSpec('vm', { extensionPath: root, useBundledInterpreter: false, command: 'xvn', file: 'a.xvn' });
assert.deepStrictEqual([spec.command, ...spec.args], ['xvn', 'vm', 'a.xvn']);

// Actually run hello.xvn through the bundled interpreter, clean env (no repo on path).
spec = buildRunSpec('run', {
  extensionPath: root, pythonPath: process.env.PYTHON || 'python3',
  file: path.join(root, 'examples', 'hello.xvn'),
});
const out = execFileSync(spec.command, spec.args, {
  encoding: 'utf8',
  env: { PATH: process.env.PATH, ...spec.env },
});
assert.ok(out.includes('Blxkhearted Xvn'), out);
assert.ok(out.includes('25'), out);
assert.ok(out.includes('adult'), out);

// Error case: broken code exits non-zero with a clear message.
const fs = require('fs'); const os = require('os');
const bad = path.join(os.tmpdir(), 'xvn-bad-test.xvn');
fs.writeFileSync(bad, 'print("x";\n');
let failed = false;
try {
  execFileSync(spec.command, ['-m', 'xvn_lang', bad],
    { encoding: 'utf8', env: { PATH: process.env.PATH, ...spec.env } });
} catch (e) { failed = true; assert.ok(String(e.stderr).length > 0); }
assert.strictEqual(failed, true);

console.log('test-runner: all passed');
