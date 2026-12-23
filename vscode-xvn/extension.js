'use strict';
const vscode = require('vscode');
const path = require('path');
const { spawn } = require('child_process');
const { formatXvn } = require('./format');
const { buildRunSpec } = require('./runner');

const BUILTINS = ['print', 'len', 'type', 'str', 'int', 'float', 'bool', 'bytes', 'input', 'range', 'assert', 'abs', 'min', 'max', 'sum', 'sorted', 'reversed', 'enumerate', 'zip', 'map', 'filter', 'keys', 'values', 'json_parse', 'json_stringify', 'read_file', 'write_file', 'now', 'sleep', 'random_int', 'random_float', 'http_get'];
const MODULES = ['math', 'json', 'time', 'random', 'fs', 'http', 'string', 'net', 'dns', 'crypto', 'bytes', 'struct', 'regex', 'csv', 'sqlite', 'os', 'sys', 'thread', 'pentest'];
const KEYWORDS = ['let', 'const', 'fn', 'class', 'extends', 'init', 'if', 'elif', 'else', 'while', 'for', 'in', 'break', 'continue', 'return', 'match', 'try', 'catch', 'throw', 'import', 'as', 'and', 'or', 'not', 'true', 'false', 'null', 'this', 'super'];

let terminal;
let output;
let extensionPath = __dirname;
function getTerminal(env) {
  if (!terminal || terminal.exitStatus) {
    terminal = vscode.window.createTerminal({ name: 'Xvn', env: env || {} });
  }
  return terminal;
}
function getOutput() {
  if (!output) output = vscode.window.createOutputChannel('Xvn');
  return output;
}
function cfg() { return vscode.workspace.getConfiguration('xvn'); }
function runSpec(mode, file) {
  return buildRunSpec(mode, {
    extensionPath,
    file,
    pythonPath: cfg().get('pythonPath', 'python3'),
    useBundledInterpreter: cfg().get('useBundledInterpreter', true),
    interpreterPath: cfg().get('interpreterPath', ''),
    command: cfg().get('command', 'xvn'),
  });
}

async function runFile(mode) {
  const editor = vscode.window.activeTextEditor;
  if (!editor || editor.document.languageId !== 'xvn') {
    vscode.window.showWarningMessage('Open an .xvn file first.');
    return;
  }
  await editor.document.save();
  const file = editor.document.fileName;
  const spec = runSpec(mode, file);
  const out = getOutput();
  out.show(true);
  out.appendLine(`\u2014 \u25b6 ${path.basename(file)} (${mode}) \u2014`);
  const child = spawn(spec.command, spec.args, {
    cwd: path.dirname(file),
    env: { ...process.env, ...spec.env },
  });
  child.stdout.on('data', d => out.append(d.toString()));
  child.stderr.on('data', d => out.append(d.toString()));
  child.on('error', err => {
    if (err.code === 'ENOENT') {
      out.appendLine(`Error: could not find "${spec.command}". Xvn needs Python 3.9+ installed.`);
      out.appendLine('Install Python, or set "xvn.pythonPath" in Settings to your Python executable.');
      vscode.window.showErrorMessage(
        `Xvn: Python not found ("${spec.command}"). Install Python 3.9+ or set xvn.pythonPath.`);
    } else {
      out.appendLine('Error: ' + err.message);
    }
  });
  child.on('close', code => {
    if (code) out.appendLine(`\u2014 exited with code ${code} \u2014`);
  });
}

function fullRange(doc) {
  return new vscode.Range(doc.positionAt(0), doc.positionAt(doc.getText().length));
}
function formatEdits(doc) {
  const text = doc.getText();
  const formatted = formatXvn(text, cfg().get('indentSize', 2));
  if (formatted === text) return [];
  return [vscode.TextEdit.replace(fullRange(doc), formatted)];
}

function activate(context) {
  extensionPath = context.extensionPath || __dirname;
  context.subscriptions.push(
    vscode.commands.registerCommand('xvn.run', () => runFile('run')),
    vscode.commands.registerCommand('xvn.runVM', () => runFile('vm')),
    vscode.commands.registerCommand('xvn.check', () => runFile('check')),
    vscode.commands.registerCommand('xvn.lint', () => runFile('lint')),
    vscode.commands.registerCommand('xvn.format', async () => {
      const editor = vscode.window.activeTextEditor;
      if (!editor) return;
      const edits = formatEdits(editor.document);
      if (edits.length) await editor.edit(b => b.replace(edits[0].range, edits[0].newText));
    }),
    vscode.commands.registerCommand('xvn.repl', () => {
      const spec = runSpec('repl');
      const term = getTerminal(spec.env); term.show(true);
      const quote = a => "'" + String(a).replace(/'/g, "'\\''") + "'";
      term.sendText([spec.command, ...spec.args].map(quote).join(' '));
    }),
    vscode.commands.registerCommand('xvn.newFile', async () => {
      const doc = await vscode.workspace.openTextDocument({
        language: 'xvn',
        content: 'print("Hello from Xvn");\nlet name = "Blxkhearted Xvn";\nprint("I am {name}");\n'
      });
      await vscode.window.showTextDocument(doc);
    }),
    vscode.commands.registerCommand('xvn.openStudio', () =>
      vscode.env.openExternal(vscode.Uri.parse('https://xvn-studio.vercel.app/'))),

    vscode.languages.registerDocumentFormattingEditProvider('xvn', {
      provideDocumentFormattingEdits: (doc) => formatEdits(doc)
    }),

    vscode.languages.registerCompletionItemProvider('xvn', {
      provideCompletionItems(doc, pos) {
        const line = doc.lineAt(pos).text.slice(0, pos.character);
        const items = [];
        const add = (label, kind, detail) => {
          const it = new vscode.CompletionItem(label, kind);
          it.detail = detail; items.push(it);
        };
        if (/import\s+$/.test(line)) {
          MODULES.forEach(m => add(m, vscode.CompletionItemKind.Module, 'Xvn module'));
          return items;
        }
        KEYWORDS.forEach(k => add(k, vscode.CompletionItemKind.Keyword, 'keyword'));
        BUILTINS.forEach(b => add(b, vscode.CompletionItemKind.Function, 'builtin'));
        MODULES.forEach(m => add(m, vscode.CompletionItemKind.Module, 'module — import ' + m + ';'));
        return items;
      }
    }),

    vscode.languages.registerHoverProvider('xvn', {
      provideHover(doc, pos) {
        const range = doc.getWordRangeAtPosition(pos, /[A-Za-z_][A-Za-z0-9_]*/);
        if (!range) return null;
        const word = doc.getText(range);
        if (BUILTINS.includes(word)) return new vscode.Hover(new vscode.MarkdownString(`**${word}** — Xvn builtin`));
        if (MODULES.includes(word)) return new vscode.Hover(new vscode.MarkdownString(`**${word}** — Xvn module. \`import ${word};\``));
        if (KEYWORDS.includes(word)) return new vscode.Hover(new vscode.MarkdownString(`**${word}** — Xvn keyword`));
        return null;
      }
    })
  );

  // Auto-format as you type, like Xvn Studio web (whitespace only).
  const timers = new Map();
  context.subscriptions.push(vscode.workspace.onDidChangeTextDocument(async (e) => {
    if (e.document.languageId !== 'xvn' || !cfg().get('autoFormat', true)) return;
    if (!e.contentChanges.length) return;
    const change = e.contentChanges[0];
    // Don't fight typing inside a string or right after a space.
    if (change.text === ' ' || change.text === '"') return;
    const key = e.document.uri.toString();
    clearTimeout(timers.get(key));
    timers.set(key, setTimeout(async () => {
      const editor = vscode.window.visibleTextEditors.find(v => v.document === e.document);
      if (!editor || !editor.selection.isEmpty) return;
      const edits = formatEdits(e.document);
      if (!edits.length) return;
      const cursor = editor.selection.active;
      await editor.edit(b => b.replace(edits[0].range, edits[0].newText),
        { undoStopBefore: false, undoStopAfter: false });
      const line = Math.min(cursor.line, e.document.lineCount - 1);
      const col = Math.min(cursor.character, e.document.lineAt(line).text.length);
      editor.selection = new vscode.Selection(line, col, line, col);
    }, cfg().get('autoFormatDelayMs', 600)));
  }));

  context.subscriptions.push(vscode.workspace.onWillSaveTextDocument((e) => {
    if (e.document.languageId === 'xvn' && cfg().get('formatOnSave', true)) {
      e.waitUntil(Promise.resolve(formatEdits(e.document)));
    }
  }));
}

function deactivate() {}
module.exports = { activate, deactivate };
