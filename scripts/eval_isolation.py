"""A throwaway Claude Code config for eval runs, with or without this plugin installed.

Shared by scripts/run-behavioral-eval.py and scripts/run-field-eval.py, so both estates
install the plugin the same way and neither imports the other.
"""
import json
import os
import pathlib
import shutil
import subprocess
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def seed_plugin(cfg: pathlib.Path, root: pathlib.Path = ROOT) -> None:
    """Install the plugin at `root` as causal-powers inside an isolated config dir,
    replicating the real installed layout (installed_plugins.json v2 +
    cache/<marketplace>/<plugin>/<version>/ + enabledPlugins in settings.json) so
    the plugin arm exercises the actual product: hooks, skills, agents, card."""
    version = json.loads((root / ".claude-plugin" / "plugin.json").read_text()).get("version", "0.0.0")
    dest = cfg / "plugins" / "cache" / "causal-powers" / "causal-powers" / version
    dest.mkdir(parents=True)
    ignore = shutil.ignore_patterns(".git", "*-workspace", "runs", "__pycache__", ".DS_Store")
    for part in (".claude-plugin", "hooks", "skills", "agents"):
        src = root / part
        if src.exists():
            shutil.copytree(src, dest / part, ignore=ignore, symlinks=False)
    (cfg / "plugins" / "installed_plugins.json").write_text(json.dumps({
        "version": 2,
        "plugins": {"causal-powers@causal-powers": [{
            "scope": "user", "installPath": str(dest), "version": version,
            "installedAt": "2026-01-01T00:00:00.000Z", "lastUpdated": "2026-01-01T00:00:00.000Z",
        }]},
    }, indent=1))
    (cfg / "plugins" / "known_marketplaces.json").write_text(json.dumps({
        "causal-powers": {"source": {"source": "github", "repo": "lancegui/causal-powers"},
                          "installLocation": str(dest), "lastUpdated": "2026-01-01T00:00:00.000Z"},
    }, indent=1))
    (cfg / "settings.json").write_text(json.dumps(
        {"enabledPlugins": {"causal-powers@causal-powers": True}}, indent=1))


def isolated_config(with_plugin: bool = False, root: pathlib.Path = ROOT) -> tuple[dict, bool]:
    """Fresh CLAUDE_CONFIG_DIR (copying credentials if file-based). Returns (env, isolated)."""
    cfg = pathlib.Path(tempfile.mkdtemp(prefix="cp-eval-config-"))
    isolated = False
    try:
        src = pathlib.Path.home() / ".claude" / ".credentials.json"
        if src.exists():
            shutil.copy(src, cfg / ".credentials.json")
        else:  # macOS: credentials live in the keychain; materialize into the sandbox
            kc = sh(["security", "find-generic-password", "-s", "Claude Code-credentials", "-w"])
            if kc.returncode == 0 and kc.stdout.strip():
                (cfg / ".credentials.json").write_text(kc.stdout)
        if (cfg / ".credentials.json").exists():
            (cfg / ".credentials.json").chmod(0o600)
        if with_plugin:
            seed_plugin(cfg, root)
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(cfg))
        env.pop("CLAUDECODE", None)  # allow nesting inside a Claude Code session
        probe = sh(["claude", "-p", "reply with exactly: ok", "--model", "claude-opus-5-5"],
                   env=env, timeout=120)
        isolated = probe.returncode == 0 and "ok" in probe.stdout.lower()
        if isolated:
            return env, True
        detail = (probe.stderr.strip() or probe.stdout.strip())[:200]
        hint = " (CLI auth: run `claude /login` in a terminal)" if "not logged in" in detail.lower() else ""
        print(f"WARNING: isolated config probe failed ({detail}){hint}; "
              "falling back to user config — baseline may be contaminated by installed plugins.")
    finally:
        if not isolated:
            shutil.rmtree(cfg, ignore_errors=True)
    env = dict(os.environ)
    env.pop("CLAUDECODE", None)
    return env, False
