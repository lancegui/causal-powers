#!/usr/bin/env bash
#
# install-codex.sh — skills-only fallback for Codex or OpenCode, or Codex referee.
# For trusted hooks use the native plugin. See docs/platforms/codex-tools.md.
#   ./scripts/install-codex.sh --referee-only  # optional named agent for the plugin
#
# Both agents load `SKILL.md` skills and an `AGENTS.md` discipline file, so one
# installer serves both. It copies the skills into the directory the agent scans
# (Codex: `~/.agents/skills` · OpenCode >=1.x: `~/.config/opencode/skills`) and
# installs the always-on discipline as a managed block in AGENTS.md. Idempotent:
# re-run any time to update (it git-pulls the cached clone and re-copies). Works
# from a clone or piped straight from the web.
#
# The only difference between the two agents is the USER-scope AGENTS.md path
# (Codex: ~/.codex/AGENTS.md · OpenCode: ~/.config/opencode/AGENTS.md). Pass
# --opencode to target OpenCode; the default is Codex. Project scope is identical
# for both (skills -> <repo>/.agents/skills, discipline -> <repo>/AGENTS.md).
#
# Copy-paste — USER scope (all your projects):
#   curl -fsSL https://raw.githubusercontent.com/lancegui/causal-powers/main/scripts/install-codex.sh | bash                 # Codex
#   curl -fsSL https://raw.githubusercontent.com/lancegui/causal-powers/main/scripts/install-codex.sh | bash -s -- --opencode  # OpenCode
#
# PROJECT scope (checked into one repo, for your team — same for either agent):
#   curl -fsSL https://raw.githubusercontent.com/lancegui/causal-powers/main/scripts/install-codex.sh | bash -s -- --project .
#
# From a local clone:
#   ./scripts/install-codex.sh                    # Codex, user scope
#   ./scripts/install-codex.sh --opencode         # OpenCode, user scope
#   ./scripts/install-codex.sh --opencode --symlink  # symlink skills (live, never stale) + discipline
#   ./scripts/install-codex.sh --project /path/to/repo
#   ./scripts/install-codex.sh --uninstall        # add --opencode to remove from OpenCode's AGENTS.md
#
# Then restart the agent (or run /skills). Requires: bash, git, python3.

set -euo pipefail

REPO_URL="https://github.com/lancegui/causal-powers"
CACHE="${CAUSAL_POWERS_HOME:-$HOME/.causal-powers}"
BEGIN="<!-- causal-powers:begin (managed by install-codex.sh — do not edit between markers) -->"
END="<!-- causal-powers:end -->"

SCOPE="user"; PROJECT_DIR=""; UNINSTALL=0; AGENT="codex"; LINK=0; REFEREE=0
while [ $# -gt 0 ]; do
  case "$1" in
    --project)    SCOPE="project"; PROJECT_DIR="${2:-$PWD}"; shift 2 ;;
    --project=*)  SCOPE="project"; PROJECT_DIR="${1#*=}"; shift ;;
    --opencode)   AGENT="opencode"; shift ;;
    --codex)      AGENT="codex"; shift ;;
    --referee-only) REFEREE=1; shift ;;
    --symlink)    LINK=1; shift ;;
    --uninstall)  UNINSTALL=1; shift ;;
    -h|--help)    sed -n '3,36p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown arg: $1" >&2; exit 2 ;;
  esac
done

die() { echo "ERROR: $*" >&2; exit 1; }
command -v git >/dev/null     || die "git not found"
command -v python3 >/dev/null || die "python3 not found"

# --- locate the source: a clone we're inside, else clone/update the cache ------
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || true)"
if [ -n "$SCRIPT_DIR" ] && [ -d "$SCRIPT_DIR/../skills" ]; then
  SRC="$(cd "$SCRIPT_DIR/.." && pwd)"
else
  if [ -d "$CACHE/repo/.git" ]; then
    echo "Updating cached clone at $CACHE/repo ..."
    git -C "$CACHE/repo" pull --quiet --ff-only || echo "  (pull skipped; using existing clone)"
  else
    echo "Cloning $REPO_URL -> $CACHE/repo ..."
    mkdir -p "$CACHE"; git clone --quiet "$REPO_URL" "$CACHE/repo"
  fi
  SRC="$CACHE/repo"
fi
[ -d "$SRC/skills" ] || die "skills/ not found in $SRC"

# --- resolve target dirs ------------------------------------------------------
# User-scope skills: Codex scans `~/.agents/skills`; OpenCode (>=1.x) scans
# `~/.config/opencode/skills`. Project scope writes `.agents/skills`. The user-
# scope AGENTS.md path is also agent-specific (Codex: ~/.codex · OpenCode:
# ~/.config/opencode). Project scope writes the repo-root AGENTS.md, read by both.
if [ "$SCOPE" = "project" ]; then
  [ -n "$PROJECT_DIR" ] || PROJECT_DIR="$PWD"
  PROJECT_DIR="$(cd "$PROJECT_DIR" && pwd)"
  SKILLS_DIR="$PROJECT_DIR/.agents/skills"
  AGENTS_FILE="$PROJECT_DIR/AGENTS.md"
elif [ "$AGENT" = "opencode" ]; then
  # OpenCode (>=1.x) auto-discovers USER skills from ~/.config/opencode/skills —
  # NOT ~/.agents/skills (which it no longer scans). Installing to the wrong dir
  # is why a prior install left stale skills behind.
  SKILLS_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills"
  AGENTS_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/AGENTS.md"
else
  SKILLS_DIR="$HOME/.agents/skills"
  AGENTS_FILE="${CODEX_HOME:-$HOME/.codex}/AGENTS.md"
fi

# Codex loads custom agent definitions outside the plugin cache. Keep this
# separate so a plugin install never needs a second copy of skills or the card.
if [ "$REFEREE" = 1 ]; then
  [ "$AGENT" = codex ] && [ "$LINK" = 0 ] || die "--referee-only is for Codex and copies one file"
  dest="${CODEX_HOME:-$HOME/.codex}/agents"
  [ "$SCOPE" != project ] || dest="$PROJECT_DIR/.codex/agents"
  role="causal-powers-referee.toml"
  marker="# Managed by Causal Powers --referee-only"
  [ ! -L "$dest/$role" ] || die "refusing to overwrite a symlink at $dest/$role"
  if [ -e "$dest/$role" ] && [ "$(head -1 "$dest/$role")" != "$marker" ]; then
    die "unmanaged agent already exists at $dest/$role"
  fi
  if [ "$UNINSTALL" = 1 ]; then
    rm -f "$dest/$role"
  else
    [ -s "$SRC/codex/agents/$role" ] || die "missing $role in this version"
    mkdir -p "$dest"
    { echo "$marker"; cat "$SRC/codex/agents/$role"; } > "$dest/$role"
    echo "Installed $dest/$role. Start a new Codex session."
  fi
  exit 0
fi

# Never write through the source repository's AGENTS.md symlink.
[ ! -L "$AGENTS_FILE" ] || die "refusing to edit a symlink at $AGENTS_FILE"

# --- uninstall ----------------------------------------------------------------
if [ "$UNINSTALL" -eq 1 ]; then
  for d in "$SRC/skills"/*/; do rm -rf "$SKILLS_DIR/$(basename "$d")"; done
  if [ -f "$AGENTS_FILE" ]; then
    python3 - "$AGENTS_FILE" "$BEGIN" "$END" <<'PY'
import sys
f,b,e=sys.argv[1],sys.argv[2],sys.argv[3]
t=open(f).read()
if b in t and e in t:
    open(f,"w").write(t.split(b)[0].rstrip("\n")+("\n" if t.split(b)[0].strip() else "")+t.split(e,1)[1].lstrip("\n"))
PY
  fi
  echo "Uninstalled Causal Powers skills from $SKILLS_DIR and the managed block from $AGENTS_FILE."
  exit 0
fi

# --- install skills: copy (default, robust for piped/web installs) or, with
# --symlink, link each skill back to the source so local edits stay live and
# never drift (best from a local clone; matches just-enough's installer). The
# AGENTS.md discipline block below is installed either way. ------------------
mkdir -p "$SKILLS_DIR" "$(dirname "$AGENTS_FILE")"
VERSION="$(sed -nE 's/.*"version":[[:space:]]*"([^"]+)".*/\1/p' "$SRC/.claude-plugin/plugin.json" 2>/dev/null | head -1)"
VERSION="${VERSION:-unknown}"
n=0
for d in "$SRC/skills"/*/; do
  name="$(basename "$d")"
  # Only real skills install (a SKILL.md marks one). Anything else — eval
  # workspaces, scratch — is skipped, and a stale copy from an older,
  # unfiltered install is pruned from the target.
  if [ ! -f "$d/SKILL.md" ]; then
    rm -rf "$SKILLS_DIR/$name"
    continue
  fi
  rm -rf "$SKILLS_DIR/$name"
  if [ "$LINK" -eq 1 ]; then
    ln -s "${d%/}" "$SKILLS_DIR/$name"
  else
    cp -R "$d" "$SKILLS_DIR/$name"
  fi
  n=$((n+1))
done
echo "$([ "$LINK" -eq 1 ] && echo Symlinked || echo Installed) $n skills -> $SKILLS_DIR"

# --- install/refresh the always-on discipline as a managed block (idempotent) -
# The card indexes the reference files by a relative path; the block ends with the absolute
# directory they were installed to, as hooks/session-start does on Claude Code.
python3 - "$AGENTS_FILE" "$SRC/hooks/session-context.md" "$BEGIN" "$END" "$VERSION" "$SKILLS_DIR" <<'PY'
import sys
from pathlib import Path
agents, src, begin, end, version, skills_dir = sys.argv[1:7]
block = open(src).read().rstrip("\n")
block += f"\n\nCausal Powers package root: {Path(src).parent.parent}"
block += f"\n\nThe reference files are under {skills_dir}/. Commands: roadmap, referee, choices, check, voice, tidy, consolidate (diagnose is Claude Code only)."
managed = f"{begin}\n<!-- causal-powers:v{version} -->\n{block}\n{end}\n"
try: cur = open(agents).read()
except FileNotFoundError: cur = ""
if begin in cur and end in cur:
    new = cur.split(begin)[0] + managed + cur.split(end, 1)[1]
    action = "Refreshed"
else:
    sep = "" if (cur == "" or cur.endswith("\n")) else "\n"
    pad = "\n" if cur.strip() else ""
    new = cur + sep + pad + managed
    action = "Added"
open(agents, "w").write(new)
print(f"{action} the Causal Powers discipline block in {agents}")
PY

if [ "$AGENT" = "opencode" ]; then PRETTY="OpenCode"; TOOLMAP="opencode-tools.md"; else PRETTY="Codex"; TOOLMAP="codex-tools.md"; fi
echo
echo "Done. Restart $PRETTY (or run /skills) to pick up the files."
echo "  • The card (always on) is the managed block in: $AGENTS_FILE"
echo "  • Reference files and the seven commands (roadmap, referee, choices, check, voice, tidy, consolidate; diagnose is Claude Code only): $SKILLS_DIR"
echo "  • This fallback installs no hooks. See $SRC/docs/platforms/$TOOLMAP"
echo "  • Update later: re-run this script.  Remove: re-run with --uninstall$([ "$AGENT" = opencode ] && echo ' --opencode')"
