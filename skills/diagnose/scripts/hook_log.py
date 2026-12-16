import os
import pathlib
import sys
from datetime import datetime

# usage: python3 hook_log.py [session id or log file] [--all]
# Prints what each Causal Powers check did in one session, in order: when it ran, what it asked,
# and what the model did next. Reads the log hooks/run writes; default is the newest one. Silent
# checks are counted, and listed with --all. Changes nothing.

LOGS = pathlib.Path(os.environ.get("CAUSAL_POWERS_LOG_DIR") or pathlib.Path.home() / ".causal-powers" / "log")
COLUMNS = ["time", "hook", "event", "agent", "outcome", "rules", "tool", "subject"]
REFEREE = {"referee-request", "referee-again", "referee-refuse", "referee-stop"}
ASKED = {
    "session-start": "read the rules card",
    "plan-resume": "pick up the recorded plan",
    "subagent-rules": "subagent: return open choices, do not settle them",
    "referee-request": "send the new choices to the referee",
    "referee-again": "send the later code to the referee too",
    "referee-refuse": "send the code to the referee before running more",
    "referee-stop": "send the code to the referee before replying",
    "referee-rows": "answer each referee row",
    "choices-gate": "add the Choices I made table",
    "choices-in-script": "ask before an open choice",
    "author-standards": "follow the econometric standards",
    "voice-r": "write R in the author's voice",
    "voice-julia": "write Julia in the author's voice",
    "voice-python": "write Python in the author's voice",
    "voice-reminder": "keep the author's voice",
    "inline-code": "put inline analysis code in a script file",
    "acquisition-card": "follow the data collection rules",
    "commit-card": "check what is staged before committing",
    "nudge-check": "how to check numbers",
    "nudge-wrong-number": "how to trace a wrong number",
    "nudge-looked-up-fact": "return every candidate for a looked-up fact",
    "nudge-referee": "use the referee for a review",
    "nudge-diagnose": "use the diagnose steps",
}


def find(name=""):
    if name and pathlib.Path(name).suffix == ".tsv":
        return pathlib.Path(name)
    if name:
        return LOGS / (name + ".tsv")
    logs = sorted(LOGS.glob("*.tsv"), key=lambda p: p.stat().st_mtime)
    return logs[-1] if logs else LOGS / "none.tsv"


def read(path):
    lines = path.read_text(errors="replace").split("\n") if path.exists() else []
    return [dict(zip(COLUMNS, l.split("\t"))) for l in lines if l.count("\t") == len(COLUMNS) - 1]


def clock(row):
    return datetime.fromisoformat(row["time"].replace("Z", "+00:00")).astimezone().strftime("%m-%d %H:%M:%S")


def call(row):
    # a tool call in a few words; only the calls the hooks watch are in the log
    subject = row["subject"].rsplit("/", 1)[-1] if row["tool"] in ("Write", "Edit") else row["subject"][:60]
    return f"{row['tool']} {subject}".strip()


def what_next(rows, i):
    row = rows[i]
    later = [r for r in rows[i + 1:] if r["agent"] == row["agent"]]
    if REFEREE & set(row["rules"].split(",")):
        # the request stands until a dispatch or the next typed prompt
        calls = 0
        for r in later:
            if r["event"] == "UserPromptSubmit":
                break
            if r["tool"] in ("Agent", "Task") and "referee" in r["subject"]:
                return f"sent it to the referee at {clock(r)[6:]}" + (f", after {calls} other call{'s' * (calls > 1)}" if calls else ", straight away")
            calls += bool(r["tool"])
        return f"has not sent it to the referee ({calls} other call{'s' * (calls != 1)} since)"
    for r in later:
        if r["event"] == "UserPromptSubmit":
            return "nothing before your next prompt"
        if r["event"] == "Stop":
            return "ended its reply"
        if r["tool"]:
            return call(r) + (" (refused)" if r["outcome"] == "refused" else "")
    return "nothing logged yet"


def table(rows, everything=False):
    cell = lambda s: s.replace("|", "\\|")
    out = ["| time | outcome | what it asked | raised by | what the model did next |", "|---|---|---|---|---|"]
    for i, r in enumerate(rows):
        if r["outcome"] == "silent" and not everything:
            continue
        asked = "; ".join(ASKED.get(x, x) for x in r["rules"].split(",") if x) or ("hook failed" if r["outcome"] == "error" else "nothing")
        by = call(r) if r["tool"] else {"Stop": "end of reply", "UserPromptSubmit": "your prompt", "SubagentStart": "subagent start"}.get(r["event"], r["event"])
        by += "" if r["agent"] == "main" else f" [{r['agent'].split(':')[-2] if ':' in r['agent'] else r['agent']}]"
        after = "" if r["outcome"] == "silent" or r["event"] in ("SessionStart", "PreCompact", "SubagentStart") else what_next(rows, i)
        out.append("| " + " | ".join(cell(x) for x in (clock(r), r["outcome"], asked, by, after)) + " |")
    return "\n".join(out)


def summary(rows):
    n = {}
    for r in rows:
        n[r["outcome"]] = n.get(r["outcome"], 0) + 1
    return f"{len(rows)} checks ran: " + ", ".join(f"{n[k]} {k}" for k in ("silent", "told", "refused", "held", "error") if k in n)


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a != "--all"]
    path = find(names[0] if names else "")
    rows = read(path)
    if not rows:
        print(f"no hook log at {path}; sessions started before version 1.2.0 have none")
    else:
        print(f"session {path.stem}, from {clock(rows[0])} to {clock(rows[-1])}")
        print(summary(rows))
        print()
        print(table(rows, "--all" in sys.argv))
