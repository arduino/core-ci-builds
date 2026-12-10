# Main-branch tools in feature-branch indexes

## Intent
Feature branches are often rebased on `main`. Their platforms then depend on
tools that only `main` published, but each branch index (`build_index` in
`.github/workflows/generate-index.yml`) only gets tools from its own version
dirs, so such indexes are missing tools.

## Goals
- Index of any non-`main` branch also includes the tools `main` published
  for the base the branch sits on.
- Archive (quarterly) indexes get the same, consistent with their era.

## Non-goals / anti-goals
- `main`'s own indexes unchanged.
- No bloat: do not copy all of `main`'s tools into every branch index.
- No time-based guessing (90-day window rejected, see Approaches).

## Approaches
- A. Copy tools from `main` dirs modified in the last 90 days. Simple, but
  needs a per-archive window, and goes empty when `main` is quiet or the
  branch was rebased earlier than the window.
- B. (chosen) Reuse the existing tag-aware range rule against `main`'s
  version dirs and `main/tagged-versions`. Branch version dirs are named
  after the `main` base they were rebased on, so the range follows the real
  base, works unchanged for archives, and never goes empty.
- C. All `main` tools. Bloats every index. Rejected.

## Design
In `build_index`, when `branch` is not `main` and
`snippets/<owner>/<repo>/main/` exists (same owner/repo):
1. Compute `lower` = greatest tag in `main/tagged-versions` strictly below
   `min_ver` (empty: no lower bound), same logic as today.
2. Copy `tools/*.json` from every `main` version dir `V` with
   `lower < V <= max_ver` into `${out_dir}/tools/`, before the branch's own
   tools are copied.
3. The branch's own tool selection stays as is. Same filename (tool name +
   version) from the branch overwrites the `main` copy: branch wins.
Version dirs are read whole, never split. Needs `build_index` to know the
branch's `owner`/`repo` (already has `owner`, `short_repo`; the main dir path
is derived from `branch_dir`).

## Left to the builder
Factor the range scan into a helper shared by the branch and `main` passes;
log which `main` range was included; verify locally by running the build
logic against `snippets/` for `nano-chandler` and `monza` and checking that
`tools/` is populated, and that `main`'s output is byte-identical.
