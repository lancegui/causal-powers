import json
import os
import pathlib
import re
import sys
from datetime import datetime

# python3 -I leaves the script's own folder off the path
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import hook_log
from transcript import blocks, load, prompt_text, tool_uses

# usage: python3 diagnose-session.py <session.jsonl> [output directory]
# One row per human prompt: what the plugin delivered, what the model did after it, and whether
# the reply carried a Choices I made table. Then the flags a machine can raise, each with the
# transcript line that shows it, then the hook log of the session when hooks/run kept one. Writes
# timeline.json. Reads the transcript and changes nothing.

SESSION = pathlib.Path(sys.argv[1]).expanduser().resolve()
OUT = pathlib.Path(sys.argv[2]).expanduser() if len(sys.argv) > 2 else pathlib.Path.home() / ".causal-powers" / "diagnose" / SESSION.stem
PLUGIN = pathlib.Path(__file__).resolve().parents[3]

# what counts as analysis code is hooks/text/code-patterns, the file hooks/script-voice reads: its
# regexes are written so grep -E and Python re read them alike, and its header says how a command
# is cut into simple commands before matching. The cutting below mirrors the hook step by step.
CODE = PLUGIN / "hooks" / "text" / "code-patterns"
rows = [l.split(None, 1) for l in CODE.read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")] if CODE.exists() else []
rows = [r for r in rows if len(r) == 2]
CMD = next((v for t, v in rows if t == "cmd"), "")
LANG = dict(v.split() for t, v in rows if t == "suffix")
SHELL_C = r"(^|[^A-Za-z0-9_./-])(bash|sh|zsh)( +-[A-Za-z]+)* +-[A-Za-z]*c[A-Za-z]* +"

evs = load([SESSION])
main = [(n, j) for _, n, j in evs if not j.get("isSidechain")]


################ which hook text is which ################

def squash(s):
    return re.sub(r"\s+", " ", s).strip()


# each text in hooks/text/ is known by its opening words, up to a {files} slot
names = {}
for f in sorted((PLUGIN / "hooks" / "text").glob("*.md")):
    names[f.stem] = squash(f.read_text()).split("{")[0][:60]
names["first-script refusal"] = "before the first new"
patterns_file = PLUGIN / "hooks" / "text" / "choice-patterns"
choice_lines = [l for l in patterns_file.read_text().splitlines() if l.strip() and not l.lstrip().startswith("#")] if patterns_file.exists() else []
card_file = PLUGIN / "hooks" / "session-context.md"
card_now = squash("\n".join(l for i, l in enumerate(card_file.read_text().splitlines()) if not (i == 0 and l.startswith("<!--")))) if card_file.exists() else ""


def holds_choice(code):
    # each line normalized as hooks/script-voice stores it: no quotes or backslashes, no comment
    for line in code.split("\n"):
        line = re.sub(r"[ \t\r\f\v]+", " ", re.sub(r"[ \t\r\f\v]*#.*$", "", re.sub(r'[\\"]', "", line))).strip(" ")
        for pattern in choice_lines:
            try:
                if re.search(pattern, line):
                    return True
            except re.error:
                pass
    return False


def patterns(tag):
    return [v.replace("<cmd>", CMD) for t, v in rows if t == tag]


def matches(tag, lines):
    return any(re.search(p, l) for p in patterns(tag) for l in lines)


def cut(text):
    # a command cut into simple commands: bash -c bodies lifted out, quoted strings removed, a new
    # line before each ; & | ( ) { }
    s = text.replace("\t", " ").replace("\r", " ")
    s = re.sub(SHELL_C + r"'([^']*)'", r"\1 ; \4 ;", s, flags=re.S)
    s = re.sub(SHELL_C + r'"(([^"\\]|\\.)*)"', r"\1 ; \4 ;", s, flags=re.S)
    s = re.sub(r"'[^']*'" + "|" + r'"([^"\\]|\\.)*"', "", s, flags=re.S)
    return re.sub(r"([;&|(){}])", r"\n\1", s).split("\n")


def cut_file(text):
    # a wrapper or a Makefile is cut line by line
    return [x for line in text.split("\n") for x in cut(line)]


def named_files(tag, lines):
    # the last word of each match: the file a run or a wrapper names
    out = []
    for l in lines:
        for p in patterns(tag):
            m = re.search(p, l)
            if m:
                w = m.group(0)[:-1] if m.group(0).endswith(" ") else m.group(0)
                out.append(re.sub(r"^[;&|(){}]", "", w.split(" ")[-1]))
    return out


def file_text(name, dirs, written):
    # the file under the cwd or a cd target, as on disk now, else as last written in this session
    paths = [name] if name.startswith("/") else [d + "/" + name for d in dirs]
    for path in paths:
        if os.path.isfile(path):
            return open(path, errors="ignore").read()
    for path in paths:
        if path in written:
            return written[path]
    return None


def data_python(lines, dirs, written):
    return any(matches("data-lib", (file_text(f, dirs, written) or "").split("\n")) for f in named_files("run-python", lines))


def wrapper_runs(lines, dirs, written):
    names = named_files("wrapper", lines) + (["Makefile", "makefile", "GNUmakefile"] if matches("make", lines) else [])
    for name in names:
        body = file_text(name, dirs, written)
        if body is not None:
            b = cut_file(body)
            if matches("run", b) or matches("wrapper-run", b) or data_python(b, dirs, written):
                return True
    return False


def classify(cmd, cwd, written):
    # (inline: "rj", "py" or "", inline analysis that the hook refuses, analysis code run)
    lines = cut(cmd)
    rj, py = matches("inline-rj", lines), matches("inline-py", lines)
    text = cmd.split("\n")
    refused = (rj and (matches("data-read", text) or holds_choice(cmd))) or (py and matches("data-lib", text))
    if refused:
        return ("rj" if rj else "py"), True, False
    # a relative path is looked up under each cd target, the last first, then the cwd
    cds = [m.group(1) for m in (re.match(r"^[;&|(){}]? *cd +([^ <>]+)", l) for l in lines) if m]
    dirs = [d if d.startswith("/") else cwd + "/" + d for d in reversed(cds)] + [cwd]
    runs = matches("run", lines) or (rj and matches("inline-run", text)) or data_python(lines, dirs, written) or wrapper_runs(lines, dirs, written)
    return ("rj" if rj else "py" if py else ""), False, runs


def named(text):
    t = squash(text)
    out = [k for k, sig in names.items() if sig and sig in t]
    if "Causal Powers — active" in t:
        out.append("card")
    return out or (["unnamed causal-powers text"] if "Causal Powers" in t or "causal-powers" in t else [])


################ split the main transcript at each human prompt ################

def turn_at(line, time=""):
    return {"line": line, "time": time, "prompt": "", "delivered": [], "refused": [], "held": [], "hook_errors": [],
            "compactions": [], "code": [], "inline": [], "agents": [], "skills": [], "notified": {}, "replies": [],
            "messages": {}, "last_time": time}


turns = [turn_at(1)]
for n, j in main:
    p = prompt_text(j)
    if p:
        turns.append(turn_at(n, j.get("timestamp", "")))
        turns[-1]["prompt"] = squash(p)[:100]
    t = turns[-1]
    t["last_time"] = j.get("timestamp") or t["last_time"]
    a = j.get("attachment") or {}
    if j.get("type") == "attachment" and a.get("type") == "hook_additional_context":
        for text in a.get("content") or []:
            for name in named(text):
                t["delivered"].append({"line": n, "event": a.get("hookEvent", ""), "text": name,
                                       "same_as_this_copy": squash(text).find(card_now) >= 0 if name == "card" and card_now else None})
    if j.get("type") == "attachment" and a.get("type", "").startswith("hook") and a.get("exitCode") not in (None, 0):
        t["hook_errors"].append({"line": n, "hook": a.get("command", a.get("hookName", "")), "exit": a.get("exitCode")})
    if j.get("type") == "system" and j.get("subtype") == "stop_hook_summary":
        for reason in j.get("hookErrors") or []:
            t["held"].append({"line": n, "text": (named(str(reason)) or ["other plugin"])[0]})
        if j.get("failedHookErrorIndexes"):
            t["hook_errors"].append({"line": n, "hook": "Stop", "exit": "failed"})
    if j.get("type") == "system" and j.get("subtype") == "compact_boundary":
        m = j.get("compactMetadata") or {}
        t["compactions"].append({"line": n, "trigger": m.get("trigger"), "tokens_before": m.get("preTokens")})
    # a background agent's report: a notification record, or a queued one when the model was mid-turn
    note = ""
    if j.get("type") == "user" and (j.get("origin") or {}).get("kind") == "task-notification":
        note = str((j.get("message") or {}).get("content"))
    if j.get("type") == "attachment" and a.get("type") == "queued_command" and a.get("commandMode") == "task-notification":
        note = str(a.get("prompt"))
    for use_id in re.findall(r"<tool-use-id>([^<]+)</tool-use-id>", note):
        t["notified"][use_id] = {"line": n, "status": (re.findall(r"<status>([^<]+)</status>", note) or [""])[0],
                                 "tokens": (a.get("usage") or {}).get("totalTokens")}
    if j.get("type") == "assistant":
        msg = j.get("message") or {}
        if msg.get("id") and msg.get("usage"):
            t["messages"][msg["id"]] = msg["usage"]
        for c in blocks(j):
            if c.get("type") == "text" and c.get("text", "").strip():
                t["replies"].append({"line": n, "text": c["text"]})


################ the tool calls of the main session, placed in their turn ################

def turn_of(line):
    return [t for t in turns if t["line"] <= line][-1]


first_write = {}
written = {}
for u in tool_uses([e for e in evs if not e[2].get("isSidechain")]):
    t = turn_of(u["line"])
    i = u["input"]
    if u["refused_by_hook"]:
        t["refused"].append({"line": u["result_line"], "tool": u["name"], "text": ", ".join(named(u["result"])) or "other plugin"})
    path = str(i.get("file_path", ""))
    if u["name"] == "Write" and not u["refused_by_hook"]:
        written[path] = str(i.get("content", ""))
    lang = LANG.get(path.rsplit(".", 1)[-1]) if "." in path else None
    if u["name"] in ("Write", "Edit") and lang:
        # a .py is data code by the text written (content, or an Edit's new_string)
        body = str(i.get("content", "")) if u["name"] == "Write" else str(i.get("new_string", ""))
        analysis = lang != "python" or matches("data-lib", body.split("\n"))
        t["code"].append({"line": u["line"], "what": u["name"].lower(), "path": path, "analysis": analysis, "refused": u["refused_by_hook"]})
        if u["name"] == "Write" and lang not in first_write:
            first_write[lang] = {"line": u["line"], "path": path, "refused": u["refused_by_hook"]}
    if u["name"] == "Bash":
        cmd = str(i.get("command", ""))
        if "CAUSAL_POWERS_DISABLED_HOOKS" in cmd:
            t["hook_errors"].append({"line": u["line"], "hook": "kill switch named in a command", "exit": ""})
        inline, analysis, runs = classify(cmd, u["cwd"] or ".", written)
        if inline:
            t["inline"].append({"line": u["line"], "command": squash(cmd)[:80], "analysis": analysis, "refused": u["refused_by_hook"]})
        if runs and not u["refused_by_hook"]:
            t["code"].append({"line": u["line"], "what": "run", "path": squash(cmd)[:80], "analysis": True, "refused": False})
    if u["name"] in ("Agent", "Task"):
        note = next((x["notified"][u["id"]] for x in turns if u["id"] in x["notified"]), None)
        reported = note["line"] if note else (None if u["launched_in_background"] else u["result_line"])
        # the referee is an agent whose type names it, as in hooks/script-voice and hooks/stop-gate
        t["agents"].append({"line": u["line"], "type": str(i.get("subagent_type", "")), "referee": "referee" in str(i.get("subagent_type", "")),
                            "background": u["launched_in_background"],
                            "reported_line": reported, "tokens": note.get("tokens") if note else None})
    if u["name"] == "Skill":
        t["skills"].append({"line": u["line"], "skill": str(i.get("skill", ""))})


################ the subagents of this session ################

subagents = []
for meta in sorted((SESSION.parent / SESSION.stem / "subagents").glob("agent-*.meta.json")):
    m = json.loads(meta.read_text())
    f = meta.with_name(meta.name.replace(".meta.json", ".jsonl"))
    sub = load([f]) if f.exists() else []
    texts = [x for _, _, j in sub if (j.get("attachment") or {}).get("type") == "hook_additional_context" for x in (j["attachment"].get("content") or [])]
    writes = [u for u in tool_uses(sub) if u["name"] in ("Write", "Edit") and str(u["input"].get("file_path", "")).rsplit(".", 1)[-1] in LANG]
    subagents.append({"path": str(f), "type": m.get("agentType", ""), "dispatched_by": m.get("toolUseId", ""), "lines": len(sub),
                      "rules_delivered": any("subagent-rules" in named(x) for x in texts), "script_writes": len(writes)})


################ per turn: the reply, the cost, and the flags ################

def seconds(a, b):
    try:
        return int((datetime.fromisoformat(b.replace("Z", "+00:00")) - datetime.fromisoformat(a.replace("Z", "+00:00"))).total_seconds())
    except ValueError:
        return None


flags = []


def flag(turn, kind, line, note):
    flags.append({"turn": turn, "flag": kind, "at": f"{SESSION}:{line}", "note": note})


labels = sorted(set(re.findall(r"plugins/cache/causal-powers/causal-powers/([^/\"\\\s]+)", SESSION.read_text(errors="ignore"))))
cards = [d for t in turns for d in t["delivered"] if d["text"] == "card"]
if not cards:
    flag(0, "card never delivered", 1, "no SessionStart text from this plugin anywhere in the transcript")
other = [d for d in cards if d["same_as_this_copy"] is False]
if other:
    flag(0, "card differs from this copy", other[0]["line"], f"the session ran another copy of the plugin, {len(other)} of {len(cards)} deliveries; cache labels seen: {', '.join(labels) or 'none'}")
for lang, w in first_write.items():
    if not w["refused"]:
        flag(0, "first script not refused", w["line"], f"first Write of a {lang} script, {w['path']}; the hook refuses only a file that does not exist yet")

rows = []
for k, t in enumerate(turns):
    reply = t["replies"][-1] if t["replies"] else {"line": t["line"], "text": ""}
    table = bool(re.search("choices i made", reply["text"], re.I))
    # stopping to ask: the last non-space character is a question mark, as in hooks/stop-gate
    asks = reply["text"].rstrip().endswith("?")
    code = [c for c in t["code"] if c["analysis"] and not c["refused"]]
    usage = list(t["messages"].values())
    row = {"turn": k, "line": t["line"], "time": t["time"], "prompt": t["prompt"],
           "delivered": t["delivered"], "refused": t["refused"], "held": t["held"], "hook_errors": t["hook_errors"],
           "compactions": t["compactions"], "code": t["code"], "inline": t["inline"], "agents": t["agents"], "skills": t["skills"],
           "reply_line": reply["line"], "reply_has_table": table, "reply_ends_asking": asks,
           "seconds": seconds(t["time"], t["last_time"]) if t["time"] else None,
           "output_tokens": sum(u.get("output_tokens") or 0 for u in usage),
           "peak_context_tokens": max([(u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0) + (u.get("cache_creation_input_tokens") or 0) for u in usage] or [0])}
    rows.append(row)

    if code and not table and not asks:
        held = [h for h in t["held"] if h["text"] == "choices-gate"]
        if held:
            flag(k, "held, still no table", reply["line"], f"the Choices gate held the reply at line {held[0]['line']}; the final reply has no table")
        else:
            flag(k, "code ran, no table, no hold", reply["line"], f"analysis code at line {code[0]['line']} ({code[0]['what']}); the final reply has no table and does not end in a question mark, the gate's test for a reply that stops to ask; read the reply, it may ask in other words")
    asked = [d for d in t["delivered"] if d["text"] == "referee-request"]
    referees = [a for a in t["agents"] if a["referee"]]
    if asked and not [a for a in referees if a["line"] > asked[0]["line"]]:
        flag(k, "referee requested, not dispatched", asked[0]["line"], "no Agent call to the referee later in this turn")
    for a in referees:
        if a["reported_line"] is None:
            flag(k, "referee dispatched, no report seen", a["line"], "no result and no task notification for this call in the transcript")
        elif a["reported_line"] > reply["line"]:
            flag(k, "reply written before the referee reported", reply["line"], f"the referee reported at line {a['reported_line']}")
    for c in t["inline"]:
        if c["analysis"] and not c["refused"]:
            flag(k, "inline analysis code ran", c["line"], c["command"])
    for e in t["hook_errors"]:
        flag(k, "hook error", e["line"], f"{e['hook']} {e['exit']}".strip())
    for c in t["compactions"]:
        after = [x for x in t["code"] if x["line"] > c["line"]]
        if after:
            flag(k, "code after a compaction", after[0]["line"], f"compaction ({c['trigger']}) at line {c['line']}; check the first actions after it against the agreed plan")
bare = [s for s in subagents if not s["rules_delivered"]]
if bare:
    flags.append({"turn": 0, "flag": "subagent started without the rules", "at": f"{bare[0]['path']}:1",
                  "note": f"{len(bare)} of {len(subagents)} subagent transcripts hold no subagent-rules text; first: {bare[0]['type']}"})


################ print the timeline, then the flags ################

def brief(row):
    d = ", ".join(sorted({x["text"] for x in row["delivered"] if x["text"] != "card"} | ({"card"} if any(x["text"] == "card" for x in row["delivered"]) else set())))
    r = ", ".join(f"{x['tool']}:{x['text']}" for x in row["refused"])
    h = ", ".join(x["text"] for x in row["held"])
    c = f"{sum(1 for x in row['code'] if x['what'] != 'run' and not x['refused'])} written, {sum(1 for x in row['code'] if x['what'] == 'run')} run" if row["code"] else ""
    a = ", ".join(("referee" if x["referee"] else x["type"] or "agent") + ("" if x["reported_line"] else " (no report)") for x in row["agents"])
    return d, r, h, c, a


print(f"session   {SESSION}")
print(f"records   {len(evs)} lines, {len(turns) - 1} human prompts, {len(subagents)} subagent transcripts")
print(f"plugin    cache labels in the transcript: {', '.join(labels) or 'none'}; card delivered {len(cards)} time(s)")
print()
for row in rows:
    d, r, h, c, a = brief(row)
    if row["turn"] == 0:
        print("before the first prompt")
    else:
        print(f"turn {row['turn']}  line {row['line']}  {row['time'][:19]}  {row['seconds'] if row['seconds'] is not None else '-'}s  out {row['output_tokens']}  context {row['peak_context_tokens']}")
        print(f"  prompt     {row['prompt']}")
    for label, value in (("delivered", d), ("refused", r), ("held", h), ("code", c), ("agents", a), ("skills", ", ".join(x["skill"] for x in row["skills"]))):
        if value:
            print(f"  {label:<10} {value}")
    if row["turn"]:
        print(f"  reply      line {row['reply_line']}: table {'yes' if row['reply_has_table'] else 'no'}, ends asking {'yes' if row['reply_ends_asking'] else 'no'}")
print()
print(f"flags     {len(flags)}")
for f in flags:
    print(f"  turn {f['turn']}  {f['flag']}  {f['at']}")
    print(f"           {f['note']}")
print()
log_rows = hook_log.read(hook_log.find(SESSION.stem))
if log_rows:
    print(f"hook log  {hook_log.find(SESSION.stem)}")
    print(hook_log.summary(log_rows))
    print(hook_log.table(log_rows))
else:
    print("not seen  no hook log for this session: a hook that ran and printed nothing leaves no record")
print("not seen  the kill switch is visible only when a command names it")

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "timeline.json").write_text(json.dumps({"session": str(SESSION), "plugin_copy": str(PLUGIN), "cache_labels": labels,
                                               "turns": rows, "subagents": subagents, "flags": flags}, indent=1))
print(f"wrote     {OUT / 'timeline.json'}")
