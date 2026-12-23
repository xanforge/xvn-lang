# 05 — Building real applications

**Goal:** build a CLI application with HTTP operations, input validation
and reporting — the shape of almost every useful tool.

## The anatomy of a real CLI

Every serious command-line program does four things, in this order:

1. **Parse arguments** — what did the user ask for?
2. **Validate input** — reject bad values early, with a clear message
   and a non-zero exit code. Never trust input, including your own.
3. **Do the work** — compute, fetch, transform. Wrap risky operations
   (network, files) in `try/catch`.
4. **Report** — one clear result a human (or another program) can read.

## Arguments

```xvn
import sys;
let args = sys.argv();          // everything after the script name
print(args);
```

```bash
xvn app.xvn Ada 82 --url https://example.com
# args == [Ada, 82, --url, https://example.com]
```

Flags are just strings in the list: `args.contains("--url")` and
`args.indexOf("--url")` find them. `sys.exit(2)` ends the program with
an exit code — `0` means success, anything else means failure. Scripts
and CI read that code, so get it right.

## Input validation

Validate at the boundary, before any real work:

```xvn
fn fail(message) {
  print("error: {message}");
  print("usage: xvn app.xvn <name> <score 0-100>");
  sys.exit(2);
}
if (len(args) < 2) { fail("name and score are required"); }
let score = null;
try { score = float(args[1]); } catch (e) { fail("score must be a number"); }
if (score < 0 || score > 100) { fail("score must be between 0 and 100"); }
```

Note the pattern: conversion can throw, so it lives in `try/catch`;
range checks are plain conditionals; every failure path prints usage
and exits `2`. Interactive input works the same way:
`let name = input("Name: ");` — then validate it exactly as strictly.

## HTTP operations

```xvn
import net;
let resp = net.http_get("https://example.com");
print(resp.status);             // 200
print(resp.headers);
print(len(resp.body));          // bytes of body text
```

`net.http_post(url, body, headers)` and
`net.request(method, url, headers, body)` cover the rest. Rules:

- Only `http://` / `https://` URLs — validate the scheme yourself
  before fetching (the checkpoint does).
- Network calls fail: timeouts, DNS, dead servers. Always `try/catch`
  and report the failure instead of crashing with a stack trace.
- Check `resp.status` before trusting `resp.body` — a 404 body is
  still a body.

## Reporting

A report is a contract with the reader: stable format, key facts first.

```
REPORT Ada: score 82 -> pass
HTTP 200 from https://example.com (559 bytes)
```

For machine readers, emit JSON instead:
`print(json.stringify({name: name, score: score}));` with `import json;`.

## Checkpoint

```bash
xvn examples/learn/05-report-cli.xvn Ada 82
# REPORT Ada: score 82 -> pass

xvn examples/learn/05-report-cli.xvn Ada 900
# error: score must be between 0 and 100
# usage: xvn 05-report-cli.xvn <name> <score 0-100> [--url <https://...>]
# (exit code 2)

xvn examples/learn/05-report-cli.xvn Ada 82 --url https://example.com
# REPORT Ada: score 82 -> pass
# HTTP 200 from https://example.com (... bytes)
```

Read [`05-report-cli.xvn`](../../examples/learn/05-report-cli.xvn) end to
end: parse → validate → work → report, nothing else.

## Build-things strategy

This is where the course turns into a portfolio. Per module, ship one
small real tool and write down what it does with sample output — that
is exactly how the eight Xvn security tools in `examples/pentest/` are
presented in the README: command, output, honest limits. A tool someone
else can run beats ten snippets only you have seen.

## Exercises

1. Add a `--json` flag to the checkpoint that prints the report as JSON.
2. Reject names longer than 40 characters with a clear error.
3. Fetch a URL from the command line and print only the status and the
   first line of the body. Handle a nonsense URL gracefully.
4. Make the exit code `1` (not `2`) when the HTTP check itself fails,
   and explain the difference between the two codes in a comment.

<details><summary>Solutions</summary>

1. `if (args.contains("--json")) { print(json.stringify({name: name, score: score, verdict: verdict})); }`
   (needs `import json;`)
2. `if (len(name) > 40) { fail("name must be 40 characters or fewer"); }`
3. Wrap `net.http_get` in `try/catch`; `resp.body.split("\n")[0]`.
4. `2` = the user called the program wrong (usage error);
   `1` = the program ran but the operation failed. The checkpoint
   already does this — find both call sites.

</details>

Next: [06 — Security tools tutorial](06-security-tools.md)
