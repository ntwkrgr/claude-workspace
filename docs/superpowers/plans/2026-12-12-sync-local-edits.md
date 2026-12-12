# Sync Past Local Edits Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers-extended-cc:subagent-driven-development (recommended) or superpowers-extended-cc:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `install.sh --pull` fast-forwards past uncommitted edits whenever they merge cleanly with GitHub.

**Architecture:** Replace the single `git pull --ff-only` with fetch, a test merge that touches no files, then `git merge --ff-only --autostash`. The warning block at the end of the script is unchanged and reports whatever is left.

**Tech Stack:** bash 3.2, git (2.40+ for syncing past local edits).

**Spec:** docs/superpowers/specs/2026-12-12-sync-local-edits-design.md

## Global Constraints

- bash 3.2 compatible; `exit 0` stays the last line; the sync step prints nothing.
- Keep `http.lowSpeedLimit=1000` and `http.lowSpeedTime=5` on the fetch.
- Never leave conflict markers, a lost edit, or a stash entry.

**User decisions (already made):**
- Pull-side sync only. No automatic commits or pushes.

## Review Focus

1. Local edit conflicts with GitHub: file untouched, still warned.
2. Diverged branches plus a local edit: edit survives, no stash entry.
3. Untracked local file that GitHub also adds: local file untouched.
4. No upstream: no `fatal` in the output.
5. Plain `./install.sh`: no fetch or merge.

---

### Task 1: Sync past local edits in install.sh

**Goal:** `install.sh --pull` fast-forwards a clone whose uncommitted edits merge cleanly, and changes nothing otherwise.

**Files:**
- Modify: `install.sh` (the `--pull` block that runs `git pull --ff-only`)
- Modify: `README.md` ("Staying in sync", first paragraph)
- Test (not committed): `$SCRATCH/sync-local-edits-test.sh`, where `$SCRATCH` is the session scratchpad

**Acceptance Criteria:**
- [ ] `duplicate` (local edit already on GitHub, which has other changes too): 0 behind, clean tree, no `out of sync`.
- [ ] `separate` (edit elsewhere in the same file): 0 behind, edit kept, output contains `(uncommitted changes)`.
- [ ] `conflict` (same line, different value): file byte-identical to before, output contains `(1 behind, uncommitted changes)`.
- [ ] `diverged` (unpushed commit plus edit): file byte-identical to before, output contains `1 behind, 1 unpushed, uncommitted changes`.
- [ ] `untracked` (local untracked file that GitHub also adds): file byte-identical to before, output contains `1 behind`.
- [ ] `clean`: 0 behind, no `out of sync`.
- [ ] `no-upstream` with an edit: edit kept, no `fatal`.
- [ ] `no-pull-flag`: still behind, edit kept.
- [ ] Every case exits 0, leaves no stash entry and no `<<<<<<<` in `claude-code/settings.json`.
- [ ] README describes the new behavior.

**Verify:** `bash $SCRATCH/sync-local-edits-test.sh` → 8 × `PASS`, exit 0.

**Steps:**

- [ ] **Step 1: Write the failing test.** Per case, use a fresh temp dir with a bare remote and clones `a` (pushes the GitHub change) and `b` (under test), seeded from the repo's working files. Run `HOME=$T/home $T/b/install.sh [--pull]`. Never touch the real `~/.claude`. Print `PASS <name>` or `FAIL <name>: <output>`; exit 1 on any FAIL.
- [ ] **Step 2: Run it.** Expected: `FAIL duplicate` and `FAIL separate`; the rest pass.
- [ ] **Step 3: Replace the `git pull` line** with the spec's Design steps 1–4, commenting what each step does:
  - fetch quietly with the low-speed limits
  - `edits="$(git -C "$repo" stash create 2>/dev/null)"`
  - when `$edits` is empty or `git merge-tree --write-tree --merge-base=HEAD @{u} "$edits"` succeeds, run `git merge -q --ff-only --autostash @{u}`
- [ ] **Step 4: Run the test.** Expected: 8 × `PASS`, exit 0.
- [ ] **Step 5: In README "Staying in sync", replace** "It does nothing if you have local changes or the branches diverge, so commit and push changes from wherever you make them." with:

  `Uncommitted edits are carried over, and any already on GitHub drop out. It changes nothing if your edits conflict with GitHub or the branches diverge. It never commits or pushes, so do that from wherever you make changes.`

- [ ] **Step 6: Commit** `install.sh` and `README.md` as `feat: sync past local edits that merge cleanly`.
