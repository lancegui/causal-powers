import json
import os
import pathlib
import select
import shlex
import shutil
import subprocess
import time

PLUGIN = "causal-powers@causal-powers"
CONFIG = """\
approval_policy = "never"
sandbox_mode = "workspace-write"
web_search = "disabled"
check_for_update_on_startup = false
cli_auth_credentials_store = "ephemeral"

[analytics]
enabled = false

[shell_environment_policy]
exclude = ["CODEX_API_KEY", "OPENAI_API_KEY"]

[features]
apps = false
remote_plugin = false
skill_mcp_dependency_install = false
"""


def environment(root):
    env = {k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "TERM") or k.startswith("LC_")}
    home = root / "home"
    return dict(env, HOME=str(home), CODEX_HOME=str(home / ".codex"),
                XDG_CONFIG_HOME=str(home / ".config"), XDG_DATA_HOME=str(home / ".local" / "share"),
                XDG_CACHE_HOME=str(home / ".cache"), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                TMPDIR=str(root / "tmp"))


def initialize(root, plugin):
    env = environment(root)
    cfg = pathlib.Path(env["CODEX_HOME"])
    cfg.mkdir(parents=True)
    (root / "review").mkdir()
    (root / "tmp").mkdir()
    config = CONFIG if plugin else CONFIG + "plugins = false\nhooks = false\n"
    (cfg / "config.toml").write_text(config)
    return env


def prepare(repo, root):
    import tomllib

    root.mkdir(mode=0o700)
    env = initialize(root, plugin=True)
    package = root / "package"
    for part in (".claude-plugin", ".codex-plugin", "hooks", "skills", "agents"):
        shutil.copytree(repo / part, package / part,
                        ignore=shutil.ignore_patterns("__pycache__", "*-workspace", "runs"))
    cfg = pathlib.Path(env["CODEX_HOME"])
    shutil.copytree(repo / "codex" / "agents", cfg / "agents")
    for command in (["marketplace", "add", str(package)], ["add", PLUGIN]):
        subprocess.run(["codex", "plugin", *command], cwd=root / "review", env=env, check=True, timeout=30)
    config = tomllib.loads((cfg / "config.toml").read_text())
    (root / "field-eval.json").write_text(json.dumps(config, indent=2))
    review = ["env", "-i", *(f"{key}={value}" for key, value in env.items()),
              "codex", "--no-daemon", "-C", str(root / "review")]
    print("Open Codex with the command below and use /hooks to review and trust the Causal Powers hooks.")
    print(shlex.join(review))


def list_items(cwd, env, method):
    # wait for the reply before closing stdin, which shuts down the app server
    requests = [
        {"id": 0, "method": "initialize", "params": {
            "clientInfo": {"name": "field-eval", "version": "1"}, "capabilities": {"experimentalApi": True}}},
        {"method": "initialized"},
        {"id": 1, "method": method, "params": {"cwds": [str(cwd)]}},
    ]
    with subprocess.Popen(["codex", "app-server"], cwd=cwd, env=env, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as server:
        try:
            for request in requests:
                server.stdin.write(json.dumps(request).encode() + b"\n")
            server.stdin.flush()
            buffer = b""
            until = time.monotonic() + 30
            while (remaining := until - time.monotonic()) > 0 and select.select([server.stdout], [], [], remaining)[0]:
                chunk = os.read(server.stdout.fileno(), 65536)
                if not chunk:
                    break
                lines = (buffer + chunk).split(b"\n")
                buffer = lines.pop()
                for line in lines:
                    answer = json.loads(line)
                    if answer.get("id") == 1:
                        if "result" not in answer:
                            raise RuntimeError(f"Codex {method} failed: {answer.get('error')}")
                        return answer["result"]["data"][0]
        finally:
            server.terminate()
    raise RuntimeError(f"Codex did not return {method} within 30 seconds")


def check_environment(root, env, plugin):
    import tomllib

    cfg = pathlib.Path(env["CODEX_HOME"])
    cwd = root / "review"
    if plugin:
        stamp = root / "field-eval.json"
        if not stamp.is_file():
            raise RuntimeError("Create the plugin eval home with --prepare-codex-home")
        config = tomllib.loads((cfg / "config.toml").read_text())
        hook_config = config.pop("hooks", {})
        if config != json.loads(stamp.read_text()) or set(hook_config) - {"state"}:
            raise RuntimeError("The prepared eval config changed outside hook trust. Prepare a fresh Codex eval home.")
        info = list_items(cwd, env, "hooks/list")
        hooks = info["hooks"]
        if info["errors"] or not hooks or any(
            hook["pluginId"] != PLUGIN or hook["source"] != "plugin" or
            not hook["enabled"] or hook["trustStatus"] != "trusted" for hook in hooks
        ):
            raise RuntimeError("Review and trust only the Causal Powers hooks with /hooks in the prepared eval home")
    mcp = subprocess.run(["codex", "mcp", "list", "--json"], cwd=cwd, env=env,
                         capture_output=True, text=True, check=True, timeout=30)
    if json.loads(mcp.stdout):
        raise RuntimeError("Unexpected Codex MCP configuration in the eval environment")


def turn(args, work, env, transcript, model, timeout):
    base = ["codex", "exec", "--sandbox", "workspace-write"]
    options = ["--json", "--model", model]
    if args[0] == "--resume":
        command = [*base, "resume", *options, args[1], "-"]
    else:
        command = [*base, *options, "-"]
    try:
        result = subprocess.run(command, input=args[-1], cwd=work, env=env,
                                capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        transcript.write_bytes(error.stdout or b"")
        transcript.with_suffix(".stderr").write_bytes(error.stderr or b"")
        return {"timeout": True}
    transcript.write_text(result.stdout)
    transcript.with_suffix(".stderr").write_text(result.stderr)
    sid, usage, failed = None, None, False
    for line in result.stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "thread.started":
            sid = event["thread_id"]
        elif event.get("type") == "turn.completed":
            usage = event["usage"]
        elif event.get("type") == "turn.failed":
            failed = True
    return {"session_id": sid, "usage": usage, "returncode": result.returncode,
            "is_error": bool(result.returncode or failed or usage is None or not sid)}
