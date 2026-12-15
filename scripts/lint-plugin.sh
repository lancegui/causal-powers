#!/usr/bin/env bash
# Lint over hooks/ and skills/: retired phrases must not come back.
# FAIL on: 5×3 / 5x3; placebo called mandatory; "# why:"; assert_join / na_audit / contract-helpers;
# a fenced code block with three or more stopifnot(; a line with |> (R advice).
# A rule that has to name a phrase in order to ban it goes in scripts/lint-allow.txt, one
# "path:pattern  # reason" per line; a hit is allowed when its path matches and the pattern is in the line.
# FAIL on any sentence of 8+ words that appears in two source files; on a skills/ markdown file over
# 1,500 words or naming a retired skill or agent; on a SKILL.md whose disable-model-invocation flag is
# wrong (true everywhere except descriptive-evidence and figure-craft); on reference files over 16,000 words in all, or typed commands over 3,000;
# on a reference file missing from the card's index, or an index entry with no file; on a copy of the
# author's always-ask list (card, author-standards, referee, causal-identification, roadmap) whose line
# lacks one of its six items or the "project record" condition.
# Run: bash scripts/lint-plugin.sh   (exit 0 = no failures)
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
python3 scripts/sync-codex-skills.py --check || exit 1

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
for top in ("hooks", "skills", "agents"):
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

# duplicate sentences: a rule lives in one file
seen = {}
for p, text in files:
    # prose only: hook scripts share shell boilerplate by design
    if not (p.endswith(".md") or p.startswith("hooks/text/")):
        continue
    # a blank line, a list item, a heading or a table row also ends a sentence; wrapped lines do not
    blocks = re.split(r"\n\s*\n|\n(?=\s*(?:[-*+|#]|\d+\.)\s)", text)
    for s in (x for b in blocks for x in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", b))):
        s = s.strip(" -*>#`\"'").lower()
        if len(re.findall(r"[a-z]{2,}", s)) >= 8:
            seen.setdefault(s, set()).add(p)
dups = sorted((s, sorted(ps)) for s, ps in seen.items() if len(ps) > 1)
for s, ps in dups:
    fails += 1
    print(f"FAIL  duplicate sentence in {', '.join(ps)}: {s[:140]}")

# reference files: short enough to be read whole, and not offered to the model as skills
INVOCABLE = {"descriptive-evidence", "figure-craft"}
RETIRED = ("using-causal-powers", "question-framing", "executing-analysis-plans",
           "data-preparation", "analysis-craft", "analysis-review", "robustness-runner")
# two budgets: a reference is read during analysis, a command (its SKILL.md takes $ARGUMENTS) only
# when the user types it, so a new command does not have to evict reference text
commands = {p.split("/")[1] for p, t in files if p.startswith("skills/") and p.endswith("/SKILL.md") and p.count("/") == 2 and "$ARGUMENTS" in t}
total = {"reference": 0, "command": 0}
for p, text in files:
    if not p.startswith("skills/") or not p.endswith(".md"):
        continue
    n = len(text.split())
    total["command" if p.split("/")[1] in commands else "reference"] += n
    if n > 1500:
        fails += 1
        print(f"FAIL  {p}: {n} words (cap 1500)")
    for name in RETIRED:
        if name in text:
            fails += 1
            print(f"FAIL  {p}: names retired {name}")
    if os.path.basename(p) == "SKILL.md":
        skill = p.split("/")[1]
        head = text.split("---")[1] if text.startswith("---") else ""
        hidden = re.search(r"^disable-model-invocation:\s*true\s*$", head, re.M) is not None
        if hidden == (skill in INVOCABLE):
            fails += 1
            print(f"FAIL  {p}: disable-model-invocation must be {'absent' if skill in INVOCABLE else 'true'}")
# the card's index names every reference file and nothing else
card = open("hooks/session-context.md", encoding="utf-8").read()
index = card.split("## Reference files", 1)[-1].split("\n## ", 1)[0] if "## Reference files" in card else ""
indexed = set(re.findall(r"(?<![/\w-])`([a-z][a-z-]+)`", index))
refs = {p.split("/")[1] for p, t in files
        if p.startswith("skills/") and p.endswith("/SKILL.md") and p.count("/") == 2 and "$ARGUMENTS" not in t}
for name in sorted(refs - indexed):
    fails += 1
    print(f"FAIL  hooks/session-context.md: index is missing reference {name}")
for name in sorted(indexed - refs):
    fails += 1
    print(f"FAIL  hooks/session-context.md: index names {name}, which is not a reference file")
# the always-ask list: each copy names all six items and the project-record condition on one line
ALWAYS_ASK = {"comparison group": r"comparison group", "dropped rows": r"dropped rows",
              "weights": r"\bweights\b", "event date": r"event date",
              "controls that could respond": r"respond to treatment",
              "missing row or zero": r"missing row\b.{0,12}\bzero", "project record": r"project record"}
for p in ("hooks/session-context.md", "hooks/text/author-standards.md", "agents/referee.md",
          "skills/causal-identification/SKILL.md", "skills/roadmap/SKILL.md"):
    lines = open(p, encoding="utf-8").read().split("\n")
    best = max(lines, key=lambda l: sum(bool(re.search(rx, l, re.I)) for rx in ALWAYS_ASK.values()))
    missing = [k for k, rx in ALWAYS_ASK.items() if not re.search(rx, best, re.I)]
    if missing:
        fails += 1
        print(f"FAIL  {p}: its always-ask line lacks {', '.join(missing)}")
for kind, cap in (("reference", 16000), ("command", 3000)):
    if total[kind] > cap:
        fails += 1
        print(f"FAIL  skills/: {total[kind]} words in {kind} files (cap {cap})")

print("----")
print(f"{fails} failure(s); skills/ holds {total['reference']} words of references (cap 16000), {total['command']} of commands (cap 3000)")
sys.exit(1 if fails else 0)
PY
