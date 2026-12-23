'use strict';
const assert = require('assert');
const { formatXvn } = require('../format');

const messy = 'print ("Blxkhearted Xvn");\nlet age = 16;\nif (age >= 18)\n{print("adult");}\nelse\n{print("minor");}\n';
const expected = 'print ("Blxkhearted Xvn");\nlet age = 16;\nif (age >= 18) {\n  print("adult");\n} else {\n  print("minor");\n}\n';
assert.strictEqual(formatXvn(messy), expected, 'if/else auto-indent');

// Idempotent
assert.strictEqual(formatXvn(expected), expected, 'idempotent');

// Nested blocks indent under parent
const nested = 'fn f() {\nif (true) {\nprint("a  b");\n}\n}\n';
assert.strictEqual(formatXvn(nested),
  'fn f() {\n  if (true) {\n    print("a  b");\n  }\n}\n', 'nested + string spaces preserved');

// Tokens never change (whitespace only)
const strip = s => s.replace(/\s+/g, '');
assert.strictEqual(strip(formatXvn(messy)), strip(messy), 'whitespace only');

// Comments preserved
assert.ok(formatXvn('// hi\nprint(1); // there\n').includes('// hi'), 'comments');

console.log('xvn-vscode format tests: 5 passed');
