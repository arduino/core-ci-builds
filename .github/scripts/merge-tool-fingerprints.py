#!/usr/bin/env python3
# Copyright (c) Arduino s.r.l. and/or its affiliate companies
# SPDX-License-Identifier: MPL-2.0
#
# Merge a satellite's metadata/tool-fingerprints.json into the per-branch
# state file snippets/<owner>/<repo>/<branch>/tool-fingerprints.json, used to
# publish the tool tag badges (see generate-tool-badges.py).
#
# Payload and state share one schema, every field optional:
#
#   {"pushed_at": <epoch>,
#    "tools": {"<tool>": {"fingerprint": "...",
#                         "tagged-version": "X.Y.Z",
#                         "tagged-fingerprint": "..."}}}
#
# The rules depend on the verified ref type of the upload:
#
# - branch: if pushed_at is not older than the stored one, set pushed_at and
#   every tool's fingerprint, and drop the fingerprint of tools missing from
#   the payload (removed tools). The tagged fields (the latest tag reachable
#   from the pushed commit) are applied regardless, but only when their
#   version is strictly higher than the stored one: a branch push may carry a
#   stale view of a force-pushed tag.
# - tag: set the tagged fields when their version is equal (force-pushed
#   tag) or higher than the stored one. Other fields are ignored.
#
# Only X.Y.Z versions are considered.
#
# With --summary, one line per meaningful change is appended to <file>: new
# tags, tools becoming stale or up to date, added and removed tools. Changes
# that do not affect any tool's status (push time, a new fingerprint for a
# tool already needing a tag) are not reported.
#
# Usage: merge-tool-fingerprints.py --ref-type {branch,tag} [--summary <file>]
#                                   <state> <payload>

import argparse
import copy
import json
import os
import re
import sys

TAGGED = ("tagged-version", "tagged-fingerprint")


def version(v):
    if not isinstance(v, str) or not re.fullmatch(r"\d+\.\d+\.\d+", v):
        return None
    return tuple(int(x) for x in v.split("."))


def merge_tagged(entry, new, allow_equal):
    new_ver = version(new.get("tagged-version"))
    if new_ver is None or not new.get("tagged-fingerprint"):
        return
    old_ver = version(entry.get("tagged-version"))
    if old_ver is None or new_ver > old_ver or (allow_equal and new_ver == old_ver):
        for k in TAGGED:
            entry[k] = new[k]


def needs_tag(entry):
    return entry.get("tagged-fingerprint") != entry["fingerprint"]


def summarize(old, new):
    old_tools, new_tools = old.get("tools", {}), new.get("tools", {})
    lines = []
    for name in sorted(set(old_tools) | set(new_tools)):
        o, n = old_tools.get(name, {}), new_tools.get(name, {})
        if "fingerprint" in n and "fingerprint" not in o:
            lines.append(f"{name}: added" + (", needs a tag" if needs_tag(n) else ""))
        elif "fingerprint" in o and "fingerprint" not in n:
            lines.append(f"{name}: removed")
        if n.get("tagged-version") and (n.get("tagged-version"), n.get("tagged-fingerprint")) != \
                (o.get("tagged-version"), o.get("tagged-fingerprint")):
            lines.append(f"{name}: tagged {n['tagged-version']}")
        if "fingerprint" in o and "fingerprint" in n and needs_tag(o) != needs_tag(n):
            lines.append(f"{name}: " + ("needs a tag" if needs_tag(n) else "up to date"))
    return lines


def merge(state, payload, ref_type):
    tools = state.setdefault("tools", {})
    new_tools = payload.get("tools", {})
    if not isinstance(new_tools, dict):
        raise ValueError("'tools' must be an object")

    if ref_type == "branch":
        pushed_at = payload.get("pushed_at")
        if not isinstance(pushed_at, int):
            raise ValueError("branch uploads need an integer 'pushed_at'")
        if pushed_at >= state.get("pushed_at", pushed_at):
            state["pushed_at"] = pushed_at
            for name, entry in tools.items():
                if name not in new_tools:
                    entry.pop("fingerprint", None)
            for name, new in new_tools.items():
                if new.get("fingerprint"):
                    tools.setdefault(name, {})["fingerprint"] = new["fingerprint"]

    for name, new in new_tools.items():
        merge_tagged(tools.setdefault(name, {}), new, allow_equal=(ref_type == "tag"))

    # drop entries left empty (e.g. a tag payload with an invalid version)
    for name in [n for n, e in tools.items() if not e]:
        del tools[name]
    return state


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ref-type", choices=("branch", "tag"), required=True)
    p.add_argument("--summary", help="file to append the summary of changes to")
    p.add_argument("state")
    p.add_argument("payload")
    args = p.parse_args()

    with open(args.payload) as f:
        payload = json.load(f)
    if not isinstance(payload, dict):
        sys.exit("payload must be a JSON object")
    state = {}
    if os.path.exists(args.state):
        with open(args.state) as f:
            state = json.load(f)

    old = copy.deepcopy(state)
    try:
        merge(state, payload, args.ref_type)
    except ValueError as e:
        sys.exit(f"invalid payload: {e}")

    with open(args.state, "w") as f:
        json.dump(state, f, indent=2, sort_keys=True)
        f.write("\n")

    if args.summary:
        with open(args.summary, "a") as f:
            for line in summarize(old, state):
                print(line, file=f)


if __name__ == "__main__":
    main()
