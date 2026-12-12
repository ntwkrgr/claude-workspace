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

- **Pull-side sync (picked):** test-merge, then fast-forward and carry the edits over. Fixes the problem, and nothing reaches GitHub unreviewed.
- **Also commit and push leftover edits:** fewer warnings, but stray or half-finished settings would spread to every machine.

## Design

In `install.sh`, the `--pull` step keeps its `git pull --ff-only`. Only when that fails, `carry_edits` runs:

1. Stop if HEAD already equals the upstream, isn't an ancestor of it, or there are no uncommitted edits. `git stash create` snapshots the edits without changing files or adding a stash entry.
2. Merge the snapshot onto the upstream with `git merge-tree`, which changes no files. Stop on conflict.
3. Stage the edits, then move the index and files straight from the snapshot to the merged result with `git read-tree -m -u`.
4. Move HEAD to the upstream with `git update-ref`, only if HEAD hasn't changed since step 1.

Files go directly from edited to merged, so edits never leave them. If overlapping runs or an outside git command block a step, the edits are still in place, the existing warning reports the clone, and the next run finishes the job. Carried-over edits end up staged.

`git merge --autostash` was tried first and dropped: it briefly removes the edits, and overlapping session starts could leave them in the stash. A lock narrowed that but couldn't cover git commands outside the script.

Accepted limits: a commit, a killed run or another finished sync during the roughly 0.2 seconds this takes can leave GitHub's changes showing as local edits, included in that commit, or in conflict. The local edit survives in each case, and git or the warning shows what is left. Only the working-file version of an edit is carried; a different staged version is dropped. A blocked sync can leave edits staged.

Diverged branches and no upstream change nothing, as today. Offline, edits can still be carried onto GitHub changes that were fetched earlier. `git merge-tree --merge-base` needs git 2.40; on older versions a clone with overlapping edits is left alone.
