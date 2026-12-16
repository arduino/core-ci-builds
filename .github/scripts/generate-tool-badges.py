#!/usr/bin/env python3
# Copyright (c) Arduino s.r.l. and/or its affiliate companies
# SPDX-License-Identifier: MPL-2.0
#
# Write a shields.io endpoint badge for each per-branch tool fingerprints
# state (see merge-tool-fingerprints.py), telling which tools have changes
# not covered by a release tag:
#
#   <snippets_dir>/<owner>/<repo>/<branch>/tool-fingerprints.json
#     -> <out_dir>/<owner>_<short_repo>_<branch>_tools.json
# where <short_repo> is <repo> without an optional 'ArduinoCore-' prefix, as for
# the package index names.
#
# A tool needs a tag if it has a current fingerprint and no tagged
# fingerprint, or a different one. Tools without a current fingerprint
# (removed, or only known from a tag run) are ignored, and no badge is
# written when no tool has one. Branch names containing '/' are not
# supported, as in the rest of the index generation.
#
# Usage: generate-tool-badges.py <snippets_dir> <out_dir>

import glob
import json
import os
import sys


def badge(state):
    tools = state.get("tools", {})
    current = {n: e for n, e in tools.items() if e.get("fingerprint")}
    if not current:
        return None
    stale = sorted(n for n, e in current.items()
                   if e.get("tagged-fingerprint") != e["fingerprint"])
    if stale:
        message, color = ", ".join(stale), "important"
    else:
        message, color = "up to date", "success"
    return {"schemaVersion": 1, "label": "tools", "message": message, "color": color}


def main():
    if len(sys.argv) != 3:
        sys.exit("usage: generate-tool-badges.py <snippets_dir> <out_dir>")
    snippets, out = sys.argv[1:]
    for path in sorted(glob.glob(os.path.join(snippets, "*", "*", "*", "tool-fingerprints.json"))):
        owner, repo, branch = os.path.relpath(os.path.dirname(path), snippets).split(os.sep)
        with open(path) as f:
            b = badge(json.load(f))
        if b is None:
            continue
        os.makedirs(out, exist_ok=True)
        short_repo = repo.removeprefix("ArduinoCore-")
        target = os.path.join(out, f"{owner}_{short_repo}_{branch}_tools.json")
        with open(target, "w") as f:
            json.dump(b, f)
            f.write("\n")
        print(f"{target}: {b['message']}")


if __name__ == "__main__":
    main()
