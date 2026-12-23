// Xvn formatter — whitespace only, never changes code tokens.
// Nested code auto-indents under its block, like Xvn Studio web.
'use strict';

function formatXvn(source, indentSize) {
  const unit = ' '.repeat(indentSize || 2);
  // Split into logical lines, protecting strings and comments.
  const lines = [];
  let cur = '', inStr = false, esc = false, inLine = false, inBlock = false;
  for (let i = 0; i < source.length; i++) {
    const c = source[i], n = source[i + 1] || '';
    if (inLine) { cur += c; if (c === '\n') { lines.push(cur.trim()); cur = ''; inLine = false; } continue; }
    if (inBlock) { cur += c; if (c === '*' && n === '/') { cur += n; i++; inBlock = false; } continue; }
    if (inStr) { cur += c; if (esc) esc = false; else if (c === '\\') esc = true; else if (c === '"') inStr = false; continue; }
    if (c === '/' && n === '/') { inLine = true; cur += c; continue; }
    if (c === '/' && n === '*') { inBlock = true; cur += c; continue; }
    if (c === '"') { inStr = true; cur += c; continue; }
    if (c === '\n') { lines.push(cur.trim()); cur = ''; continue; }
    cur += c;
  }
  if (cur.trim()) lines.push(cur.trim());

  // Join a lone "{" to the previous line and "else" to a lone "}".
  // Expand "{ stmt; }" one-liners into block lines.
  const expanded = [];
  for (const raw of lines) {
    const t = collapseOutside(raw).trim();
    const m = t.match(/^\{\s*(.+?)\s*\}$/);
    if (m && !t.startsWith('{"')) { expanded.push('{', m[1], '}'); }
    else expanded.push(raw);
  }

  const joined = [];
  for (const raw of expanded) {
    const line = collapseOutside(raw).trim();
    if (!line) { joined.push(''); continue; }
    if (line === '{' && joined.length && joined[joined.length - 1]) {
      joined[joined.length - 1] += ' {'; continue;
    }
    if (/^else\b/.test(line) && joined.length && joined[joined.length - 1] === '}') {
      joined[joined.length - 1] = '} ' + line; continue;
    }
    if (/^catch\b/.test(line) && joined.length && joined[joined.length - 1] === '}') {
      joined[joined.length - 1] = '} ' + line; continue;
    }
    joined.push(line);
  }

  const out = [];
  let depth = 0;
  for (const line of joined) {
    if (!line) { if (out.length && out[out.length - 1] !== '') out.push(''); continue; }
    const opens = countOutside(line, '{'), closes = countOutside(line, '}');
    const leadClose = line.startsWith('}') ? 1 : 0;
    const level = Math.max(0, depth - leadClose);
    out.push(unit.repeat(level) + line);
    depth = Math.max(0, depth + opens - closes);
  }
  while (out.length && out[out.length - 1] === '') out.pop();
  return out.join('\n') + '\n';
}

function collapseOutside(line) {
  let out = '', inStr = false, esc = false, pendingSpace = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (inStr) { out += c; if (esc) esc = false; else if (c === '\\') esc = true; else if (c === '"') inStr = false; continue; }
    if (c === '"') { if (pendingSpace && out) out += ' '; pendingSpace = false; inStr = true; out += c; continue; }
    if (/\s/.test(c)) { pendingSpace = true; continue; }
    if (pendingSpace && out) out += ' ';
    pendingSpace = false; out += c;
  }
  return out;
}

function countOutside(line, ch) {
  let n = 0, inStr = false, esc = false;
  for (let i = 0; i < line.length; i++) {
    const c = line[i];
    if (inStr) { if (esc) esc = false; else if (c === '\\') esc = true; else if (c === '"') inStr = false; continue; }
    if (c === '"') { inStr = true; continue; }
    if (c === '/' && line[i + 1] === '/') break;
    if (c === ch) n++;
  }
  return n;
}

module.exports = { formatXvn };
