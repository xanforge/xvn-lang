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

Running uses the `xvn` CLI from
[xvn-lang](https://github.com/xanforge/xvn-lang):

```bash
git clone https://github.com/xanforge/xvn-lang
cd xvn-lang && pip install .   # provides the `xvn` command
```

If `xvn` is not on PATH, the extension falls back to
`python3 -m xvn_lang` (works when xvn-lang is in your workspace).
Settings: `xvn.command`, `xvn.pythonPath`, `xvn.fallbackToPython`,
`xvn.autoFormat`, `xvn.formatOnSave`, `xvn.indentSize`.

## Install

From the `.vsix` file: VS Code → Extensions → `...` menu →
**Install from VSIX...** → pick `xvn-studio-1.0.0.vsix`.
Or from a terminal: `code --install-extension xvn-studio-1.0.0.vsix`.

Marketplace publishing needs a publisher account; the vsix installs
directly without one.

## Develop

```bash
npm test          # formatter tests
npm run package   # build xvn-studio-1.0.0.vsix
```

Press `F5` in VS Code to launch an Extension Development Host.

MIT License. By Blxkhearted Xvn.
