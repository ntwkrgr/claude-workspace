#!/usr/bin/env bash
# Links this repo's Claude config into ~/.claude. Safe to re-run.
# The SessionStart hook in settings.json runs it with --pull on every session.
set -uo pipefail

repo="$(cd "$(dirname "$0")" && pwd -P)"
claude="$HOME/.claude"
backup="$claude/backup-$(date +%Y%m%d-%H%M%S)"

# Stops without changes if another clone that still exists owns ~/.claude
owner="$(readlink "$claude/settings.json")"
if [[ "$owner" == */claude-code/settings.json && "$owner" != "$repo/claude-code/settings.json" && -e "$owner" ]]; then
  echo "warning: ~/.claude is linked to ${owner%/claude-code/settings.json}, not $repo. Delete one clone, then re-run install.sh."
  exit 1
fi

# Keeps the git status at the end from locking the index, which can stop another run from restoring its edits
export GIT_OPTIONAL_LOCKS=0

# Fast-forwards to the remote, carrying uncommitted edits over; does nothing on conflicting edits, divergence, or no network
if [[ "${1:-}" == "--pull" ]] && git -C "$repo" -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=5 fetch -q >/dev/null 2>&1; then
  # Clears a sync lock older than 1 minute (left by a killed run), then takes the lock, retrying for about 2 seconds
  lock="$(git -C "$repo" rev-parse --absolute-git-dir)/install-sync.lock"
  find "$lock" -maxdepth 0 -mmin +1 -delete 2>/dev/null
  tries=0
  until mkdir "$lock" 2>/dev/null || (( ++tries > 20 )); do sleep 0.1; done

  # Syncs only while holding the lock, so overlapping runs can't disturb each other's edits
  if (( tries <= 20 )); then
    # Pins the upstream commit, so a fetch by another run can't change it between the test merge and the real one
    upstream="$(git -C "$repo" rev-parse -q --verify @{u} 2>/dev/null)"
    # Snapshots uncommitted edits to tracked files as a commit, without changing files or the stash list; empty when there are none
    # Then test-merges the snapshot onto the upstream, and fast-forwards only if both steps succeed
    if edits="$(git -C "$repo" stash create 2>/dev/null)" &&
      { [[ -z "$edits" ]] || git -C "$repo" merge-tree --write-tree --merge-base=HEAD "$upstream" "$edits" >/dev/null 2>&1; }; then
      git -C "$repo" merge -q --ff-only --autostash "$upstream" >/dev/null 2>&1
    fi
    rmdir "$lock" 2>/dev/null
  fi
fi

# Symlinks $2 to $1, first moving anything else already at $2 into the backup folder
link() {
  local src="$1" dest="$2"
  if [[ "$(readlink "$dest")" == "$src" ]]; then
    return
  fi
  if [[ -e "$dest" || -L "$dest" ]]; then
    mkdir -p "$(dirname "$backup/${dest#"$claude"/}")"
    mv "$dest" "$backup/${dest#"$claude"/}"
    echo "backed up ~/.claude/${dest#"$claude"/} to ${backup/#$HOME/~}"
  fi
  mkdir -p "$(dirname "$dest")"
  ln -s "$src" "$dest"
  echo "linked ~/.claude/${dest#"$claude"/}"
}

# Global instructions and settings
link "$repo/AGENTS.md" "$claude/AGENTS.md"
link "$repo/CLAUDE.md" "$claude/CLAUDE.md"
link "$repo/claude-code/settings.json" "$claude/settings.json"

# Hook scripts and superpowers config, one link per file
for f in "$repo"/claude-code/hooks/* "$repo"/claude-code/superpowers/*; do
  link "$f" "$claude/${f#"$repo"/claude-code/}"
done

# Skills, one link per skill folder (leaves the app-managed skills/synced alone)
for d in "$repo"/skills/*/; do
  link "${d%/}" "$claude/skills/$(basename "$d")"
done

# Removes links into this repo whose target was deleted from the repo
for l in "$claude"/* "$claude"/hooks/* "$claude"/superpowers/* "$claude"/skills/*; do
  if [[ -L "$l" && ! -e "$l" && "$(readlink "$l")" == "$repo"/* ]]; then
    rm "$l"
    echo "removed ~/.claude/${l#"$claude"/}"
  fi
done

# Flags missing tools the synced config depends on
command -v jq >/dev/null || echo "warning: hooks/block-env-edits.sh and hooks/statusline.sh need jq (brew install jq / sudo apt install jq)"
command -v node >/dev/null || echo "warning: the subagent status line (hooks/statusline.js) needs node"

# With --pull, prints one line if this clone is behind GitHub, has unpushed commits, has uncommitted changes, or is off main
if [[ "${1:-}" == "--pull" ]]; then
  # Reads unpushed (left) and behind (right) commit counts against the upstream; both are 0 when there is no upstream
  read -r unpushed behind <<<"$(git -C "$repo" rev-list --left-right --count HEAD...@{u} 2>/dev/null || echo 0 0)"
  # Reads the checked-out branch name; empty when HEAD is detached
  branch="$(git -C "$repo" symbolic-ref --short -q HEAD 2>/dev/null)"

  # Builds a comma-separated list of only the applicable parts, in the order behind, unpushed, uncommitted, branch
  parts=""
  [[ "$behind" -gt 0 ]] && parts="$behind behind"
  [[ "$unpushed" -gt 0 ]] && parts="${parts:+$parts, }$unpushed unpushed"
  [[ -n "$(git -C "$repo" status --porcelain 2>/dev/null)" ]] && parts="${parts:+$parts, }uncommitted changes"
  [[ "$branch" != main ]] && parts="${parts:+$parts, }on ${branch:-detached HEAD}, not main"

  # Prints the warning line for Claude to relay, only when at least one part is present
  [[ -n "$parts" ]] && echo "warning: claude-workspace on this machine is out of sync with GitHub ($parts). Tell the user this at the start of your first reply, and that ~/Developer/claude-workspace needs a commit/push or pull."
fi
exit 0
