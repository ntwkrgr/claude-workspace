# Sync past local edits

## Why

`install.sh --pull` runs at every session start, but `git pull --ff-only` refuses when an uncommitted edit touches a file that also changed on GitHub. On 2026-12-12 this left a Mac 6 commits behind, even though its two edits were already on GitHub word for word. Clones should stay in sync without help, especially when there is nothing new locally.

## Goals

- Fast-forward whenever uncommitted edits merge cleanly with GitHub, and carry the edits over.
- Edits already on GitHub disappear, leaving a clean clone and no warning.

## Non-goals

- No automatic commits or pushes. Edits that aren't on GitHub stay uncommitted, and the existing warning still reports them.
- No change to the warning's wording or conditions.

## Must not happen

- Conflict markers in a live file. `~/.claude/settings.json` links into this repo.
- A lost local edit or a leftover stash entry.

## Approaches

- **Pull-side sync (picked):** test-merge, then fast-forward with `--autostash`. Fixes the problem, and nothing reaches GitHub unreviewed.
- **Also commit and push leftover edits:** fewer warnings, but stray or half-finished settings would spread to every machine.

## Design

In the `--pull` block of `install.sh`:

1. Fetch, with the same low-speed limits as today.
2. Snapshot uncommitted edits to tracked files with `git stash create`, which changes no files and adds no stash entry.
3. If there is a snapshot, test-merge it onto the upstream with `git merge-tree`, which also changes no files.
4. If there is no snapshot or the test merge is clean, run `git merge --ff-only --autostash @{u}`. Otherwise do nothing.

Diverged branches, no upstream and no network change nothing, as today. `git merge-tree --merge-base` needs git 2.40; on older versions the test merge fails, so a clone with local edits is left alone.
