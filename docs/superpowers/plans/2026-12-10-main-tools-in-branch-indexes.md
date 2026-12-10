# Main-branch tools in feature-branch indexes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Non-`main` branch indexes also include the tools `main` published for the base the branch sits on.

**Architecture:** Move the version helpers and the tool-range copy out of the workflow's inline script into a sourced, unit-testable bash file. `build_index` calls it twice: first against `main`'s version dirs (non-`main` branches only), then against the branch's own dirs, so the branch wins on filename clashes.

**Tech Stack:** bash, GitHub Actions workflow `.github/workflows/generate-index.yml`.

**Spec:** `docs/superpowers/specs/2026-12-10-main-tools-in-branch-indexes-design.md`

## Global Constraints

- Range rule: `(greatest tag strictly below min_ver, max_ver]`; no tags file means no lower bound.
- Same owner/repo only: main dir is `snippets/<owner>/<repo>/main/`; skip if absent or if the branch is `main`.
- Branch's own tool files overwrite `main`'s on same filename.
- `main`'s own index output must be unchanged.
- Version dirs are read whole, never split.

## Review Focus

- Branch with no `tagged-versions` and a `main` dir: main tools have lower bound from main's tags, not from the branch's file.
- `min_ver` below every main tag: lower bound empty, all main dirs up to `max_ver` included.
- Branch `max_ver` greater than any main dir: all main dirs above `lower` included, no error.
- Main version dir with no `tools/` subdir: skipped silently.
- Branch named `main` or repo without a `main` dir: no main pass.

---

### Task 1: Extract tool-range helper (no behavior change)

**Files:**
- Create: `.github/scripts/tool-range.sh`
- Create: `tests/test-tool-range.sh`
- Modify: `.github/workflows/generate-index.yml` (helpers at `version_max`..`version_gt`, and the tool copy block in `build_index`)

**Interfaces:**
- Produces (sourced file): `version_max`, `version_min`, `version_gte`, `version_gt` (as in the workflow today), and
  `copy_tools <src_branch_dir> <min_ver> <max_ver> <out_tools_dir>`: `src_branch_dir` ends with `/`; reads `<src_branch_dir>tagged-versions` for the lower bound, lists version dirs itself with `ls -Ad */`, copies `<dir>/tools/*.json` for dirs in `(lower, max_ver]`, prints `Including tools from <src_branch_dir> version dirs in (<lower|none>, <max_ver>]`.

- [ ] **Step 1: Write the failing test** `tests/test-tool-range.sh`: builds a temp tree with tags `1.0.0`, `1.1.0` and dirs `1.0.0 1.0.1 1.1.0 1.1.1`, each with a distinct `tools/t-<ver>.json`; sources `.github/scripts/tool-range.sh`; asserts `copy_tools tree/ 1.0.1 1.1.1 out` yields exactly `t-1.0.1 t-1.1.0 t-1.1.1`; `copy_tools tree/ 1.0.0 1.0.1 out2` yields `t-1.0.0 t-1.0.1`... (lower is greatest tag strictly below `1.0.0`, none, so all up to max: `t-1.0.0 t-1.0.1`); a tree without `tagged-versions` yields everything up to `max_ver`.
- [ ] **Step 2: Run** `bash tests/test-tool-range.sh`. Expected: FAIL (file missing).
- [ ] **Step 3: Implement** `tool-range.sh` by moving the helpers and the lower-bound plus copy loop out of `build_index` unchanged in logic.
- [ ] **Step 4: Wire the workflow:** `source .github/scripts/tool-range.sh` before the helpers' old location; `build_index` calls `copy_tools "$branch_dir" "$min_ver" "$max_ver" "${out_dir}/tools"` in place of the removed block. Keep the staging-dir copy where it is.
- [ ] **Step 5: Run** `bash tests/test-tool-range.sh`. Expected: PASS. Also `bash -n` the extracted workflow script and `python3 -c "import yaml;yaml.safe_load(open('.github/workflows/generate-index.yml'))"`.
- [ ] **Step 6: Commit** the three files: `refactor: move tool range selection to a sourced script`.

### Task 2: Add the main-branch pass

**Files:**
- Modify: `.github/workflows/generate-index.yml` (`build_index`, comment block above it)
- Modify: `tests/test-tool-range.sh`

**Interfaces:**
- Consumes: `copy_tools` from Task 1.

- [ ] **Step 1: Write failing tests** in `tests/test-tool-range.sh`, sourcing a second helper `copy_main_tools <branch_dir> <min_ver> <max_ver> <out_tools_dir>` (derives main dir as `$(dirname "${branch_dir%/}")/main/`; no-op if branch basename is `main` or main dir absent). Cases from Review Focus: feature branch with main tags `1.0.0 1.1.0`, `min_ver 1.0.1`, `max_ver 1.1.1`: out has main's `t-1.0.1 t-1.1.0 t-1.1.1`; branch with own `t-1.1.1` same filename but different content: after main pass then branch pass, content is the branch's; branch named `main`: out stays empty; no main dir: out empty, exit 0; main dir without `tools/`: no error.
- [ ] **Step 2: Run** the test. Expected: FAIL (`copy_main_tools` not defined).
- [ ] **Step 3: Implement `copy_main_tools`** in `tool-range.sh` as a thin wrapper over `copy_tools`.
- [ ] **Step 4: Wire `build_index`:** call `copy_main_tools` immediately before the branch's own `copy_tools`; extend the "Tool selection logic" comment with one paragraph on the main pass and the branch-wins rule.
- [ ] **Step 5: Run** the test. Expected: PASS. Then dry-run on real data: for `snippets/arduino/ArduinoCore-zephyr/nano-chandler/` with `min_ver`/`max_ver` `1.0.1`/`1.1.1`, call `copy_main_tools` into a temp dir and confirm it lists `main` tools; for `main/`, confirm empty.
- [ ] **Step 6: Commit** `feat(generate-index): include main tools in feature-branch indexes`.
