# claude-workspace

My Claude Code setup, shared across machines. `~/.claude` symlinks into this repo, so editing a skill or setting on any machine edits the repo.

## New machine

```bash
git clone https://github.com/ntwkrgr/claude-workspace.git ~/Developer/claude-workspace
~/Developer/claude-workspace/install.sh
brew install jq node   # or: sudo apt install jq nodejs — jq for the .env guard, node for the status line
```

Then start Claude Code once. Plugins listed in `settings.json` install from their marketplaces.

## Staying in sync

A SessionStart hook runs `install.sh --pull` each session: it fast-forwards this repo and links any new skills. Uncommitted edits are carried over (and staged), and any already on GitHub drop out. Your files stay as they are if your edits or untracked files conflict with GitHub, or the branches diverge. Carrying edits over needs git 2.40 or later. It never commits or pushes, so do that from wherever you make changes. If this clone is behind GitHub, has unpushed commits, has uncommitted changes, or isn't on main, the hook tells Claude, and Claude warns you at the start of the session.

Anything `install.sh` replaces goes to `~/.claude/backup-<timestamp>/`. Keep one clone per machine: if `~/.claude` is already linked to another clone that still exists, `install.sh` warns and changes nothing.

## What's linked

| Repo path | Linked at |
|-----------|-----------|
| `AGENTS.md` | `~/.claude/AGENTS.md` (global instructions) |
| `CLAUDE.md` | `~/.claude/CLAUDE.md` (imports `AGENTS.md`) |
| `claude-code/settings.json` | `~/.claude/settings.json` (plugins, hooks, preferences) |
| `claude-code/hooks/*` | `~/.claude/hooks/*` (includes `statusline.sh`, the status line, and `statusline.js`, the subagent status line) |
| `claude-code/superpowers/*` | `~/.claude/superpowers/*` |
| `skills/<name>` | `~/.claude/skills/<name>` |

`skills/no-email` is a mod (function hook), not a skill: Claude Code auto-loads it from `~/.claude/skills/` and it strips the `userEmail` block from the context sent to the model. Org policy on Team/Enterprise logins can skip it; check with `claude --debug` for a `no-email: prompt.context bypassed by ...` line.

Not synced: account-synced skills (`~/.claude/skills/synced/`, delivered by the Claude app), `settings.local.json` (per-machine overrides), plugin install state, and MCP servers in `~/.claude.json`.
