"""Exercise the installed Codex CLI's plugin discovery without a model call or hook trust."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

from field_eval_codex import list_items

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = "causal-powers@causal-powers"

with tempfile.TemporaryDirectory() as temp:
    work = Path(temp).resolve()
    home = work / "home"
    home.mkdir()
    env = {"PATH": os.environ["PATH"], "HOME": str(home), "CODEX_HOME": str(home / ".codex")}
    (home / ".codex").mkdir()
    package = work / "plugin source"
    for directory in (".claude-plugin", ".codex-plugin", "agents", "skills", "hooks"):
        shutil.copytree(ROOT / directory, package / directory,
                        ignore=shutil.ignore_patterns("*.pyc", "__pycache__", "*-workspace", ".DS_Store"))

    version = json.loads((package / ".codex-plugin/plugin.json").read_text())["version"]
    assert json.loads((package / ".claude-plugin/plugin.json").read_text())["version"] == version
    assert json.loads((package / ".claude-plugin/marketplace.json").read_text())["plugins"][0]["version"] == version

    for args in (["marketplace", "add", str(package)], ["add", PLUGIN]):
        subprocess.run(["codex", "plugin", *args, "--json"], cwd=work, env=env,
                       check=True, stdout=subprocess.PIPE, timeout=30)

    # The server reads the selected hook manifest and the skills from the cache.
    hooks = list_items(work, env, "hooks/list")
    assert not hooks["errors"], hooks["errors"]
    found = [hook for hook in hooks["hooks"] if "codex.py" in hook.get("command", "")]
    expected_events = json.loads((package / "hooks/codex.json").read_text())["hooks"]
    assert {hook["eventName"] for hook in found} == {key[0].lower() + key[1:] for key in expected_events}, str(hooks)[:900]
    assert all(hook["pluginId"] == PLUGIN for hook in found)
    skills = list_items(work, env, "skills/list")["skills"]
    expected = {"causal-powers:" + path.parent.name for path in (package / "skills").glob("*/SKILL.md")}
    loaded = {item["name"] for item in skills if "causal-powers" in item["path"]}
    assert loaded == expected, (expected - loaded, loaded - expected)
    print(f"PASS  Codex discovered {len(found)} native hooks and {len(loaded)} skills in a fresh install")
