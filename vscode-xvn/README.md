# Xvn Studio for VS Code

Xvn language support in VS Code, by **Blxkhearted Xvn** — the desktop
companion to [Xvn Studio web](https://xvn-studio.vercel.app/) and the
[Xvn language](https://github.com/xanforge/xvn-lang).

## Features

- **Syntax highlighting** for `.xvn` files — keywords, strings with
  `"{name}"` interpolation, numbers, classes, builtins, modules, pipes
  (`|>`), match (`=>`), comments.
- **Snippets** — `print`, `let`, `fn`, `ifelse`, `forin`, `class`, `try`,
  `match`, `import`, `hello`, `sevrr` (SEV 1:8 check), `pentest`.
- **Auto-format** — nested code automatically indents under its block as
  you type (after a short pause), on save, and with `Shift+Alt+F`.
  Whitespace only; strings and comments are never touched.
- **Run** — ▶ button in the editor title, `Ctrl+Enter`, or right-click →
  *Xvn: Run File*. Also *Run (Bytecode VM)*, *Check Syntax*, *Lint*,
  and *Open REPL* from the Command Palette.
- **Completions + hover** for keywords, builtins and modules
  (`import ` suggests modules).
- **New File from Template** and **Open Xvn Studio (Web)** commands.

## Run requirements

> **Requires Python 3.9+ installed.** That is the only requirement.

The Xvn interpreter is **bundled inside this extension**
(`interpreter/xvn_lang`), so installing the extension is all you need —
no separate repo download, no `pip install`, no `xvn` CLI on PATH.
Run spawns your Python with the bundled interpreter and streams
`print()` output and errors to the **Xvn** output panel.

```xvn
print("Blxkhearted Xvn");
let age = 24;
print(age + 1);
if (age >= 18) {
  print("adult");
} else {
  print("minor");
}
```

If Python is not found, Run tells you so. Point the extension at your
Python in Settings:

| Setting | Default | Meaning |
|---|---|---|
| `xvn.pythonPath` | `python3` | Python 3.9+ executable (`python` on Windows, or a full path) |
| `xvn.useBundledInterpreter` | `true` | Use the interpreter bundled in this extension |
| `xvn.interpreterPath` | *(empty)* | Override: directory containing your own `xvn_lang` package |
| `xvn.autoFormat` / `xvn.formatOnSave` / `xvn.indentSize` | `true` / `true` / `2` | Formatting |

Try Xvn with no install at all in the browser:
[Xvn Studio web](https://xvn-studio.vercel.app/).

## Install

From the `.vsix` file: VS Code → Extensions → `...` menu →
**Install from VSIX...** → pick `xvn-studio-1.1.0.vsix`.
Or from a terminal: `code --install-extension xvn-studio-1.1.0.vsix`.

Marketplace publishing needs a publisher account; the vsix installs
directly without one.

## Develop

```bash
npm test                 # formatter + bundled-runner tests (actually runs hello.xvn)
npm run sync-interpreter # refresh interpreter/ from a sibling xvn-lang checkout
npm run package          # build xvn-studio-1.1.0.vsix
```

Press `F5` in VS Code to launch an Extension Development Host.

MIT License. By Blxkhearted Xvn.
