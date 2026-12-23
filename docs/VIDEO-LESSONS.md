# Xvn video lesson scripts

Ready-to-record scripts. Strategy: teach people to **build things**, not
syntax in the abstract. Every episode ends with a runnable program and one
link. Record screen + voice; phone recording is fine — clean single take,
code large enough to read on a phone screen (zoom the editor).

Playground used on screen: <https://xvn-showcase.vercel.app>
Full editor: <https://xvn-studio.vercel.app> · Repo:
<https://github.com/xanforge/xvn-lang>

Status line to keep in every description (trust, not hype):
"Xvn is young. Spec vs implemented vs experimental:
github.com/xanforge/xvn-lang/blob/main/docs/STATUS.md"

---

## Episode 1 — "Your first useful Xvn program in 15 minutes" (~15 min)

Hook (0:00–0:20, on camera or voice over playground):
"You know Python. In the next fifteen minutes you'll write a real expense
report CLI in a language you've never seen — Xvn. No install needed to
follow along."

| Time | Screen | Say / do |
|---|---|---|
| 0:20 | Playground, empty editor | "This runs in your browser. Same code runs locally with `xvn run`." |
| 1:00 | Type `let name = "Ada"; print("Hello, {name}!");` Run | Point at `let`, `;`, interpolation without `f`. |
| 3:00 | Paste expenses list of maps | "Maps are dicts with dot access." |
| 5:00 | Write `fn total(rows)` + loop | Compare to Python `def` live. |
| 7:00 | `filter(fn(e) {...})`, ternary flag | "Lambda, but multi-line with closures." |
| 9:00 | `match` label + pipe `expenses \|> total` | One sentence each; don't dwell. |
| 11:00 | Switch to terminal: `report.xvn` with `sys.argv()` + validation | Run `all`, `work`, `bogus` (exit 2). This is the payoff. |
| 13:30 | Split `money.xvn` / `main.xvn`, import | "Modules are just other .xvn files." |
| 14:30 | STATUS.md on screen | "What's real, what's experimental — it's all written down." CTA: playground link + repo. |

Code: [START-HERE-15-MINUTES.md](START-HERE-15-MINUTES.md) verbatim —
every snippet there is test-run, so nothing breaks on camera.

## Episode 2 — "I built security tools in my own language" (~10 min)

Hook: "Eight security assessment tools, written in Xvn itself. Authorized
labs only — here's what dogfooding your own language actually looks like."

- 0:30 — The rule first: `pentest.authorize(true)`, your lab or written
  permission, `--authorized` on every CLI tool. Say it before any demo.
- 1:30 — Offline tools (safe anywhere): JWT audit on the demo token,
  secrets scan on a fake config, findings redacted on screen.
- 4:00 — Localhost lab: header audit grade F, web audit one pass
  (fingerprint, cookie flags, CORS reflection, open redirect, robots).
- 7:00 — Directory discovery against the lab; show `/admin` + `/.env` hits.
- 8:30 — The honest distinction: "These are assessment tools. They prove
  what you can build in Xvn, not that Xvn itself is secure. Plain `xvn`
  is not a sandbox — `--sandbox` and `--isolated` exist for untrusted code."
- 9:30 — CTA: rebuild a simplified version yourself (curriculum module 06).

## Episode 3 — "Modules: stop writing one-file programs" (~8 min)

Hook: "One file is a script. Modules make it a project."
Build the report CLI, extract `money.xvn`, import it two ways
(`import "money.xvn" as money;`), show nested imports, cached shared
state, and the clean circular-import error. End: `xvn init myapp` +
`xvn.json` + lockfile in 60 seconds.

## Episode 4 — "Classes, closures, match — the intermediate trio" (~10 min)

Build the grade book live
([`examples/showcase/grade-book.xvn`](../examples/showcase/grade-book.xvn)):
class + `init` + `this`, throw/catch validation, then a closure counter,
then `match` grading. Python side-by-side only where it differs.

## Episode 5 — "Under the hood: bytecode, VM, transpile to C" (~12 min)

Same fib program, three engines: interpreter, `xvn vm`, `xvn dis` (read
the bytecode), `xvn c` (subset → C → compile → run). State the limits
plainly: C subset is int/string/list; self-hosted interpreter exists,
level-2 unverified. This episode is for language nerds — link STATUS.md.

## Episode 6 — "Ship it: packaging without Python pain" (~8 min)

`xvn doctor`, the single-file `xvn.pyz`, installers, `xvn pkg` with
semver + lockfile, Open VSX extension Run button. Honest close: zipapp
still needs Python 3.9+ present; native binaries are the next milestone,
not a shipped claim.

## Shorts (60s each, cut from the episodes)

1. "Python f-string vs Xvn interpolation" — Ep.1 1:00.
2. "Lambda vs `fn(e) {}`" — Ep.1 7:00.
3. "JWT alg=none in 20 seconds" — Ep.2 1:30 (demo token only).
4. "`xvn dis` — read your own bytecode" — Ep.5.
5. "My language runs its own security tools" — Ep.2 hook.

## Recording checklist

- [ ] Editor font ≥ 18px, dark theme, notifications off
- [ ] Every command pre-run once (scripts above are verified; re-verify
      after any language change)
- [ ] Security demos only against localhost lab / demo tokens, with the
      authorization line said out loud
- [ ] Description: playground, repo, STATUS.md, episode code link
- [ ] No stats you can't source; no "production-ready" claims
