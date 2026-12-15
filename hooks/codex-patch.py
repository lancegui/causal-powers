"""Send the scripts in a Codex apply_patch call through the shared write hook."""

import json
import os
from pathlib import Path
import re
import subprocess
import sys

VOICE_HOOK = Path(__file__).resolve().with_name("script-voice")
FILE_HEADER = re.compile(r"\*\*\* (Add|Update|Delete) File: (.+)")
# The suffixes hooks/script-voice treats as scripts; read its shared suffix file when one exists.
SCRIPT_SUFFIXES = (".R", ".r", ".Rmd", ".rmd", ".qmd", ".jl", ".py")


def patch_files(patch):
    lines = patch.strip().split("\n")
    if lines[0].strip() != "*** Begin Patch" or lines[-1].strip() != "*** End Patch":
        return []

    files = []
    for line in lines[1:-1]:
        line = line.rstrip("\r")
        header = FILE_HEADER.fullmatch(line)
        if header:
            operation, path = header.groups()
            files.append({"operation": operation, "path": path.strip(), "added": []})
            continue
        if not files:
            return []

        change = files[-1]
        if line.startswith("+") and change["operation"] != "Delete":
            change["added"].append(line[1:])
        elif change["operation"] == "Update" and line.startswith("*** Move to: "):
            change["path"] = line[len("*** Move to: "):].strip()
        elif change["operation"] == "Update" and (
            line.startswith((" ", "-", "@@ ")) or line in {"", "@@", "*** End of File"}
        ):
            continue
        else:
            return []

    return [change for change in files if change["operation"] != "Delete"]


def run_voice(event, path, change, preflight):
    tool = "Write" if change["operation"] == "Add" else "Edit"
    field = "content" if tool == "Write" else "new_string"
    payload = dict(event, tool_name=tool, tool_input={"file_path": path, field: "\n".join(change["added"])})
    env = dict(os.environ, CP_PATCH_FILE_PATH=path, CP_PATCH_PREFLIGHT="1" if preflight else "0")
    result = subprocess.run(
        ["bash", str(VOICE_HOOK)], input=json.dumps(payload, ensure_ascii=False),
        text=True, stdout=subprocess.PIPE, env=env,
    )
    return json.loads(result.stdout).get("hookSpecificOutput", {}) if result.stdout.strip() else {}


event = json.load(sys.stdin)
tool_input = event.get("tool_input")
if event.get("tool_name") != "apply_patch" or not isinstance(tool_input, dict):
    sys.exit(0)
patch = tool_input.get("command")
if not isinstance(patch, str):
    sys.exit(0)

cwd = event.get("cwd") or os.getcwd()
changes = []
for change in patch_files(patch):
    if change["path"].endswith(SCRIPT_SUFFIXES):
        path = str(Path(cwd) / change["path"])
        changes.append((path, change))

reasons = []
for path, change in changes:
    if change["operation"] == "Add":
        result = run_voice(event, path, change, preflight=True)
        if result.get("permissionDecision") == "deny":
            reasons.append(result["permissionDecisionReason"])

output = {"hookEventName": "PreToolUse"}
if reasons:
    output.update(permissionDecision="deny", permissionDecisionReason="\n\n".join(reasons))
else:
    contexts = []
    for path, change in changes:
        result = run_voice(event, path, change, preflight=False)
        if result.get("additionalContext"):
            contexts.append(result["additionalContext"])
    if contexts:
        output["additionalContext"] = "\n\n".join(dict.fromkeys(contexts))

if len(output) > 1:
    print(json.dumps({"hookSpecificOutput": output}))
