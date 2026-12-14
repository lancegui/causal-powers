#!/usr/bin/env bash
# Lint over hooks/ and skills/: retired phrases must not come back.
# FAIL on: 5×3 / 5x3; placebo called mandatory; "# why:"; assert_join / na_audit / contract-helpers;
# a fenced code block with three or more stopifnot(; a line with |> (R advice).
# A rule that has to name a phrase in order to ban it goes in scripts/lint-allow.txt, one
# "path:pattern  # reason" per line; a hit is allowed when its path matches and the pattern is in the line.
# WARN (exit 0) on any sentence of 8+ words that appears in two source files.
# Run: bash scripts/lint-plugin.sh   (exit 0 = no failures)
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1

python3 - <<'PY'
import os, re, sys

allow = []
for raw in open("scripts/lint-allow.txt", encoding="utf-8"):
    line = raw.rstrip("\n")
    if not line.strip() or line.startswith("#"):
        continue
    entry, _, reason = line.partition("  # ")
    path, _, pat = entry.partition(":")
    if not pat or not reason.strip():
        print(f"FAIL  lint-allow.txt: needs path:pattern  # reason: {line}")
        sys.exit(1)
    allow.append((path, pat, [False]))

files = []
for top in ("hooks", "skills"):
    for d, _, names in os.walk(top):
        for n in sorted(names):
            p = os.path.join(d, n)
            try:
                files.append((p, open(p, encoding="utf-8").read()))
            except (UnicodeDecodeError, OSError):
                pass
files.sort()

rules = [
    ("5x3", re.compile(r"5×3|5x3")),
    ("placebo mandatory", re.compile(r"placebo[^.]*mandatory|mandatory[^.]*placebo", re.I)),
    ("# why:", re.compile(r"# why:")),
    ("helper names", re.compile(r"assert_join|na_audit|contract-helpers")),
    ("|>", re.compile(r"\|>")),
]

hits = []
for p, text in files:
    lines = text.split("\n")
    for i, l in enumerate(lines, 1):
        for name, rx in rules:
            if rx.search(l):
                hits.append((p, i, name, l))
    fence, count, first = None, 0, None
    for i, l in enumerate(lines, 1):
        if l.lstrip().startswith("```"):
            if fence is None:
                fence, count, first = i, 0, None
            else:
                if count >= 3:
                    hits.append((p, first, f"{count} stopifnot( in one code block", lines[first - 1]))
                fence = None
        elif fence is not None and "stopifnot(" in l:
            count += l.count("stopifnot(")
            first = first or i

fails = 0
for p, i, name, l in hits:
    ok = [a for a in allow if a[0] == p and a[1] in l]
    for a in ok:
        a[2][0] = True
    if not ok:
        fails += 1
        print(f"FAIL  {p}:{i}: {name}: {l.strip()[:160]}")
for path, pat, used in allow:
    if not used[0]:
        print(f"note  unused allowlist entry: {path}:{pat}")

# duplicate sentences (warn only until step 6)
seen = {}
for p, text in files:
    # a blank line, a list item, a heading or a table row also ends a sentence; wrapped lines do not
    blocks = re.split(r"\n\s*\n|\n(?=\s*(?:[-*+|#]|\d+\.)\s)", text)
    for s in (x for b in blocks for x in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", b))):
        s = s.strip(" -*>#`\"'").lower()
        if len(s.split()) >= 8:
            seen.setdefault(s, set()).add(p)
dups = sorted((s, sorted(ps)) for s, ps in seen.items() if len(ps) > 1)
for s, ps in dups:
    print(f"WARN  duplicate sentence in {', '.join(ps)}: {s[:140]}")

print("----")
print(f"{fails} failure(s), {len(dups)} duplicate-sentence warning(s)")
sys.exit(1 if fails else 0)
PY
