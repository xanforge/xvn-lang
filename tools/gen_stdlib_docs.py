#!/usr/bin/env python3
"""Generate docs/STDLIB.md from the module registry (single source of truth)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from xvn_lang.interpreter import Interpreter
from xvn_lang.stdlib_lib import REGISTRY, catalogue


def main():
    interp = Interpreter()
    order = ["Core", "Math", "Text", "Data structures", "Encoding & formats",
             "Date & time", "Finance & Nigeria", "Web & network", "Security",
             "Files & system", "Science & life", "Developer tools"]
    rows = sorted(catalogue(), key=lambda r: (order.index(r[1]), r[0]))
    lines = [
        "# Xvn standard library",
        "",
        f"**{len(rows)} importable modules.** Import by name:",
        "",
        "```xvn",
        "import statistics;",
        "print(statistics.mean([1, 2, 3]));",
        "",
        "import stdlib;",
        "print(stdlib.count());            // total modules",
        'print(stdlib.describe("slug"));   // what a module does',
        'print(stdlib.search("median"));   // find modules by keyword',
        "```",
        "",
        "Pure modules are allowed in `--sandbox` mode; filesystem/process/",
        "network modules (marked **system**) are denied there. Every module",
        "also carries its description at runtime as `<module>.doc`.",
        "",
    ]
    current = None
    for name, category, description, safe in rows:
        if category != current:
            current = category
            lines += [f"## {category}", ""]
        tag = "" if safe else " · **system** (not in sandbox)"
        lines.append(f"### `{name}`{tag}")
        lines.append("")
        lines.append(description + ".")
        if name in REGISTRY:
            values = REGISTRY[name][3](interp)
            fns = sorted(k for k in values if k != "doc")
            lines.append("")
            lines.append("Functions: " + ", ".join(f"`{f}`" for f in fns))
        lines.append("")
    out = os.path.join(os.path.dirname(__file__), "..", "docs", "STDLIB.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"wrote {out} ({len(rows)} modules)")


if __name__ == "__main__":
    main()
