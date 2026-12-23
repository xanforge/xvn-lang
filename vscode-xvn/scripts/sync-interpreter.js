'use strict';
// Refresh the bundled interpreter from a sibling xvn-lang checkout.
const fs = require('fs');
const path = require('path');
const root = path.join(__dirname, '..');
const src = process.argv[2] || path.join(root, '..', 'xvn-lang', 'xvn_lang');
if (!fs.existsSync(path.join(src, '__main__.py'))) {
  console.error('xvn_lang not found at', src, '- pass its path as an argument');
  process.exit(1);
}
const dest = path.join(root, 'interpreter', 'xvn_lang');
fs.rmSync(dest, { recursive: true, force: true });
fs.cpSync(src, dest, { recursive: true, filter: s => !s.includes('__pycache__') });
console.log('Bundled interpreter synced from', src);
