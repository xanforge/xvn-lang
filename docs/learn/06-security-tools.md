# 06 — Security tools tutorial

**Goal:** use Xvn's security assessment tools — directory discovery, JWT
audit, CORS check — against **authorized labs only**, and understand
what each finding actually means.

> **The rule, before any command:** only test systems you own or have
> written permission to test — your own lab on `127.0.0.1`, a bug-bounty
> program's published scope, or a client engagement. Everything in this
> module targets a local lab. Pointing these tools at someone else's
> system without permission is not research; it is unauthorized access.
> These are *assessment* tools: they demonstrate what can be built in
> Xvn, they do not prove Xvn itself is secure (see
> [../../SECURITY.md](../../SECURITY.md)).

## The toolkit

All assessment logic is pure Xvn in
[`xvn_lang/lib/pentest.xvn`](../../xvn_lang/lib/pentest.xvn), imported as
a module (module 04). Every active function refuses to run until you
call `pentest.authorize(true)` — your conscious word that the target is
in scope. The ready-made CLIs in `examples/pentest/` demand an
`--authorized` flag for the same reason.

```xvn
import pentest;
pentest.authorize(true);   // ONLY for targets you may test
```

## Set up your lab

The simplest authorized target is a local file server:

```bash
mkdir -p /tmp/xvn-lab/admin && echo "lab" > /tmp/xvn-lab/admin/index.html
python3 -m http.server 8080 --directory /tmp/xvn-lab --bind 127.0.0.1
```

That gives you a real `http://127.0.0.1:8080` to assess. For CORS and
cookie findings you need a deliberately weak app (reflected
`Access-Control-Allow-Origin`, flagless cookies) — the test suite's lab
in `tests/test_pentest_tools.py` is exactly that; read it, it is a
compact model of the mistakes this module detects.

## Directory discovery

Servers expose paths nobody linked to: `/admin`, `/.env`, `/.git/HEAD`,
`/swagger`. Discovery asks for each candidate and records what answers:

```bash
xvn examples/pentest/dir-enum.xvn http://127.0.0.1:8080 --authorized
#   200  /admin  (... bytes)
```

```xvn
let hits = pentest.dir_enum("http://127.0.0.1:8080", pentest.default_paths());
for hit in hits { print("{hit.status} {hit.path} ({hit.length} bytes)"); }
```

Reading findings: a `200` on `/.env` or `/.git/HEAD` is critical (secrets
and source code); `403` means "exists but forbidden" — still information;
`404` is the healthy answer for anything not meant to be public. Bring
your own wordlist file as the third argument to go deeper — on your lab.

## JWT audit (offline)

A JSON Web Token is three base64url segments: header, payload,
signature. The audit decodes and inspects — **it does not verify the
signature**, and says so. Never trust a token because an audit looks
clean; verification is the server's job with its secret/key.

```bash
xvn examples/pentest/jwt-audit.xvn <your-own-token>
```

```xvn
let r = pentest.jwt_audit(token);
print(r.header); print(r.payload);
for f in r.findings { print("  ! {f}"); }
```

Findings to know:

- **`alg=none`** — unsigned token; catastrophic if a server accepts it.
- **No `exp` claim** — the token may never expire; a leak is forever.
- **Sensitive claims in the payload** — payloads are readable by anyone
  holding the token; secrets do not belong there.
- **Empty signature segment** — same family as `alg=none`.

Audit only tokens issued to you (your own app, your own session).

## CORS check

Cross-Origin Resource Sharing decides which websites may read a
response. The dangerous pattern is reflecting any `Origin` back in
`Access-Control-Allow-Origin` **with**
`Access-Control-Allow-Credentials: true` — any site can then read
authenticated responses as the victim.

```xvn
let cors = pentest.cors_check("http://127.0.0.1:8080/");
print("allow-origin={cors.allow_origin} credentials={cors.allow_credentials} vulnerable={cors.vulnerable}");
```

`vulnerable=true` means arbitrary-origin reflection with credentials.
A fixed allowlist of your own domains, or `*` *without* credentials for
truly public data, are the safe shapes.

## One-pass web audit

`examples/pentest/web-audit.xvn <url> --authorized` combines fingerprint,
cookie flags (`HttpOnly`/`Secure`/`SameSite`), risky HTTP methods
(`TRACE`/`PUT`/`DELETE`), CORS, open-redirect and `robots.txt` mapping.
Cookie flags matter: `HttpOnly` blocks script access to the cookie,
`Secure` keeps it on HTTPS, `SameSite` limits cross-site sending.

## Checkpoint

Offline JWT audit — no lab needed:

```bash
xvn examples/learn/06-security-lab.xvn
```

```
JWT header: {alg: none, typ: JWT}
JWT payload: {sub: learner}
  ! alg=none: unsigned token accepted if server does not verify
  ! no exp claim: token may never expire
  ! empty signature segment
(signature not verified — audit only, never trust a token on this)
```

Then, with your lab running:

```bash
xvn examples/learn/06-security-lab.xvn http://127.0.0.1:8080 --authorized
```

Directory discovery, CORS and cookie results in one report. Without
`--authorized` it refuses — try it, that refusal is a feature.

## Build-things strategy (authorized labs)

- **Lab first, always.** Every tool gets proven against a target you
  control before it ever sees a scoped program. The test suite does
  this in CI; you do it on `127.0.0.1`.
- **Dogfood the language.** These tools are pure Xvn on `net`/`crypto`/
  `dns` primitives — building assessment tools is how Xvn's stdlib gets
  stress-tested. Your own tool (a header checker, a robots mapper) is
  both a portfolio piece and a language test.
- **Report like a professional:** finding, evidence (status, header,
  path), impact, fix. Redact secrets — `pentest.secrets_scan` never
  echoes a full secret, and neither should you.
- **Scope is a contract.** In a bounty program, the scope page is your
  authorization; outside it, stop. Keep the `--authorized` habit even
  when the tool would let you skip it.

## Exercises

1. Run the checkpoint without `--authorized` against your lab URL.
   What exactly refuses, and where in the code?
2. Create `/.env` (fake contents) in your lab directory and re-run
   directory discovery. Why is that finding worse than `/admin`?
3. Audit a JWT you create yourself with an `exp` claim and a real
   signature segment. Which findings disappear, and what does the audit
   still *not* prove?
4. Read `cors_check` in `pentest.xvn`. What Origin does it send, and
   what two response headers together make `vulnerable` true?

<details><summary>Solutions</summary>

1. The checkpoint's `elif` branch exits `2` before
   `pentest.authorize(true)` is ever called; the library guard is the
   second line of defence.
2. `.env` typically holds credentials; `200` there is secret disclosure,
   not just an exposed page. (Fake contents only — never real secrets.)
3. `alg=none`/no-`exp`/empty-signature findings clear; signature
   validity is still unverified — only the issuer's key can prove it.
4. A foreign test origin; reflected `Access-Control-Allow-Origin`
   plus `Access-Control-Allow-Credentials: true`.

</details>

Next: [07 — Advanced: bytecode VM & transpilation](07-vm-and-transpilation.md)
