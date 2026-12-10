# Copyright (c) Arduino s.r.l. and/or its affiliate companies
# SPDX-License-Identifier: MPL-2.0
#
# Version helpers and tool selection for the index generation. Meant to be
# sourced by .github/workflows/generate-index.yml (and by tests/).

version_max() { printf '%s\n' "$@" | sort -V | tail -n 1; }
version_min() { printf '%s\n' "$@" | sort -V | head -n 1; }
version_gte() { [ "$(version_max "$1" "$2")" = "$1" ]; }
version_gt()  { version_gte "$1" "$2" && [ "$1" != "$2" ]; }

# copy_tools <src_branch_dir> <min_ver> <max_ver> <out_tools_dir>
#
# Copies the tools of the version dirs of <src_branch_dir> (ends with '/')
# that fall in the range (greatest tag < min_ver, max_ver]. Tags are read
# from <src_branch_dir>tagged-versions; with no tags file or no tag below
# <min_ver> the range has no lower bound.
#
# All of the branch's version dirs are scanned: a needed tool may have been
# added in a dir whose platforms are not part of the index being built.
copy_tools() {
  local branch_dir=$1 min_ver=$2 max_ver=$3 out_tools=$4
  local tag lower="" ver version_dir versions
  local tag_file="${branch_dir}tagged-versions"

  # Greatest tag strictly below min_ver (empty: include all tools)
  if [ -f "$tag_file" ]; then
    while read -r tag; do
      [ -n "$tag" ] && version_gt "$min_ver" "$tag" || continue
      if [ -z "$lower" ] || version_gt "$tag" "$lower"; then lower=$tag; fi
    done < "$tag_file"
  fi
  echo "Including tools from ${branch_dir} version dirs in (${lower:-none}, ${max_ver}]"

  versions=$(cd "$branch_dir" && ls -Ad */ 2>/dev/null | tr -d '/') || versions=""
  for ver in ${versions}; do
    version_gt "$ver" "$max_ver" && continue
    [ -n "$lower" ] && ! version_gt "$ver" "$lower" && continue
    version_dir="${branch_dir}${ver}/"
    cp "${version_dir}tools/"*.json "${out_tools}/" 2>/dev/null || true
  done
}

# copy_main_tools <branch_dir> <min_ver> <max_ver> <out_tools_dir>
#
# Feature branches are rebased on main and may depend on tools only main
# published. Copies those from the sibling main/ dir of the same owner/repo,
# using the same range rule as copy_tools, evaluated on main's own version
# dirs and tags. Call it before copy_tools for the branch itself, so the
# branch's own tool wins on a same-name clash. No-op for main itself or when
# there is no main dir.
copy_main_tools() {
  local branch_dir=$1 min_ver=$2 max_ver=$3 out_tools=$4
  local main_dir
  main_dir="$(dirname "${branch_dir%/}")/main/"
  [ "$(basename "${branch_dir%/}")" != "main" ] && [ -d "$main_dir" ] || return 0
  copy_tools "$main_dir" "$min_ver" "$max_ver" "$out_tools"
}
