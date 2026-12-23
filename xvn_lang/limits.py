"""Resource limits + sandbox policy for Xvn.

Default (non-sandbox) limits are generous guards against accidents
(infinite loops still run until max_steps/deadline if set). Sandbox
limits are tight and paired with capability denial in stdlib: no
filesystem, network, os, threads, sqlite, shell, or file imports.

IMPORTANT: the in-process sandbox is capability restriction, not OS
isolation. For hostile code use `xvn run --isolated` (subprocess +
POSIX rlimits + wall-clock kill) inside a container/VM.
"""
import time
from dataclasses import dataclass, replace
from .errors import XvnError

@dataclass
class Limits:
    max_steps: int = 0            # 0 = unlimited (statement+expr ticks)
    timeout: float = 0.0          # seconds, 0 = unlimited
    max_string: int = 10_000_000
    max_list: int = 10_000_000
    max_int_bits: int = 1_000_000
    max_output_chars: int = 0     # 0 = unlimited
    max_call_depth: int = 400

    @classmethod
    def sandbox(cls, timeout=5.0, max_steps=2_000_000):
        return cls(max_steps=max_steps, timeout=timeout,
                   max_string=1_000_000, max_list=1_000_000,
                   max_int_bits=65_536, max_output_chars=100_000,
                   max_call_depth=200)

# Modules allowed in sandbox mode. Everything else (fs, file, os, sys,
# net, dns, http, sqlite, thread) is denied at import time.
SANDBOX_MODULES = {"math", "string", "random", "json", "time",
                   "crypto", "bytes", "struct", "regex", "csv"}
# Builtins denied in sandbox mode.
SANDBOX_DENIED_BUILTINS = {"read_file", "write_file", "http_get", "input",
                           "apply", "call_method", "get_member",
                           "argv", "shift_argv"}

class Governor:
    """Counts steps, enforces deadline/allocation/output caps."""
    def __init__(self, limits):
        self.limits = limits or Limits()
        self.steps = 0
        self.output_chars = 0
        self.filename = '<xvn>'; self.source = ''
        self.module_cache = {}   # resolved path -> namespace values (shared)
        self.import_stack = []   # [(key, display)] for cycle detection
        self.deadline = (time.monotonic() + self.limits.timeout
                         if self.limits.timeout else None)
    def tick(self, node=None):
        self.steps += 1
        lim = self.limits
        if lim.max_steps and self.steps > lim.max_steps:
            raise XvnError(f"resource limit: max steps ({lim.max_steps}) exceeded",
                           getattr(node, "line", 1), getattr(node, "col", 1), self.source, self.filename)
        if self.deadline is not None and (self.steps & 1023) == 0:
            if time.monotonic() > self.deadline:
                raise XvnError(f"resource limit: timeout ({lim.timeout}s) exceeded",
                               getattr(node, "line", 1), getattr(node, "col", 1), self.source, self.filename)
    def remaining(self):
        """Seconds until deadline, or None if unbounded."""
        if self.deadline is None: return None
        return max(0.0, self.deadline - time.monotonic())
    def sleep(self, seconds):
        """Sleep bounded by the deadline: a long sleep must not bypass
        the timeout cap (sandbox/isolated). Raises on expiry."""
        secs = float(seconds)
        if secs < 0: raise XvnError("sleep: duration must be >= 0")
        rem = self.remaining()
        if rem is not None and secs > rem:
            time.sleep(rem)
            raise XvnError(f"resource limit: timeout ({self.limits.timeout}s) exceeded")
        time.sleep(secs)
        return None
    def check_size(self, value, node=None):
        lim = self.limits
        if isinstance(value, (str, bytes)) and len(value) > lim.max_string:
            raise XvnError(f"resource limit: string/bytes too large (>{lim.max_string})",
                           getattr(node, "line", 1), getattr(node, "col", 1), self.source, self.filename)
        if isinstance(value, (list, dict)) and len(value) > lim.max_list:
            raise XvnError(f"resource limit: list/map too large (>{lim.max_list})",
                           getattr(node, "line", 1), getattr(node, "col", 1), self.source, self.filename)
        if isinstance(value, int) and not isinstance(value, bool) \
                and value.bit_length() > lim.max_int_bits:
            raise XvnError(f"resource limit: integer too large (>{lim.max_int_bits} bits)",
                           getattr(node, "line", 1), getattr(node, "col", 1), self.source, self.filename)
        return value
    def check_pow(self, base, exp, node=None):
        if isinstance(base, int) and isinstance(exp, int) and exp > 0 and abs(base) > 1:
            est_bits = exp * max(1, abs(base).bit_length())
            if est_bits > self.limits.max_int_bits:
                raise XvnError("resource limit: exponentiation result too large",
                               getattr(node, "line", 1), getattr(node, "col", 1), self.source, self.filename)
    def add_output(self, text):
        self.output_chars += len(text) + 1
        lim = self.limits
        if lim.max_output_chars and self.output_chars > lim.max_output_chars:
            raise XvnError(f"resource limit: output too large (>{lim.max_output_chars} chars)")

def check_regex(pattern, text):
    """Heuristic ReDoS guard: length caps + nested-quantifier rejection.
    Not a proof of safety; sandbox timeout is the backstop for the
    interpreter, and --isolated kills the process."""
    if len(str(pattern)) > 1000:
        raise XvnError("resource limit: regex pattern too long (>1000)")
    if len(str(text)) > 1_000_000:
        raise XvnError("resource limit: regex input too large (>1M chars)")
    import re as _re
    if _re.search(r"\([^)]*[+*][^)]*\)\s*[+*]|\([^)]*\|[^)]*\)\s*[+*]", str(pattern)):
        raise XvnError("regex rejected: nested quantifier (catastrophic backtracking risk)")
