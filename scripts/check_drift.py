#!/usr/bin/env python3
"""check_drift.py - is this repository still the core commit its README names?

Every area README says "The lifecycle skills are the shared pipeline at core
commit `<sha>`". Nothing verified that sentence, and on 2 January the fleet sat
two commits behind the core while all eleven READMEs named the older commit. That
is the same failure as a skill claiming a capability no check can see: a sentence
asserting a state, with no instrument behind it.

This is the instrument. It reads the sha out of README.md, gets the core at that
commit, and compares every core-owned file against it. The six paths an area owns
(scripts/area-owned.txt) are skipped, because those are the area's to write.

Run from the repository root, in an area or in the core. In the core the README
names no core commit, so it reports that and exits 0.

Usage
  check_drift.py [--area .] [--core-dir ../research-skills | --core-url URL]

Exit 0 when the tree matches the core commit it names, 1 when it has drifted,
2 when the check could not run (no git, no network, a sha the core does not have).
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
OWNED_FILE = os.path.join(HERE, "area-owned.txt")
DEFAULT_URL = "https://github.com/LORDOOLAA/research-skills.git"
CORE_COMMIT = re.compile(r"at core commit `([0-9a-f]{7,40})`")


def owned() -> set[str]:
    out = set()
    with open(OWNED_FILE, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            out.add(line.partition("  ")[0].strip())
    return out


def git(args: list[str], cwd: str | None = None) -> str:
    proc = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed: {proc.stderr.strip()[-300:]}")
    return proc.stdout


def blob_id(data: bytes) -> str:
    """Git's own id for these bytes, so an area file can be compared with a core blob."""
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def core_at(sha: str, core_dir: str | None, core_url: str) -> tuple[str, str]:
    """A git directory holding the commit, and the commit id to read it by."""
    if core_dir:
        full = git(["rev-parse", sha], core_dir).strip()
        return core_dir, full
    tmp = tempfile.mkdtemp(prefix="core-drift-")
    git(["init", "-q", tmp])
    # Fetch the branches, not the sha. GitHub will not serve an arbitrary commit
    # by name - "couldn't find remote ref" is what a shallow fetch of a sha
    # returns - and a depth-1 fetch of a branch does not carry the commit an area
    # names when that area is behind. The core is small; take the branches.
    git(["-C", tmp, "fetch", "-q", core_url, "+refs/heads/*:refs/remotes/core/*"])
    proc = subprocess.run(["git", "-C", tmp, "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        print(f"cannot check: the core at {core_url} has no commit {sha}. The README names a "
              f"commit that is on no branch of the core, so the area's claim cannot be "
              f"verified either way.", file=sys.stderr)
        raise SystemExit(2)
    return tmp, proc.stdout.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--area", default=".", help="the repository to check")
    ap.add_argument("--core-dir", default=None, help="a local core checkout, instead of fetching")
    ap.add_argument("--core-url", default=DEFAULT_URL)
    args = ap.parse_args()

    readme = os.path.join(args.area, "README.md")
    if not os.path.exists(readme):
        print(f"cannot check: {readme} does not exist")
        return 2
    match = CORE_COMMIT.search(open(readme, encoding="utf-8", errors="replace").read())
    if not match:
        print("ok      this README names no core commit, so there is nothing to drift from")
        return 0
    sha = match.group(1)

    core, full = core_at(sha, args.core_dir, args.core_url)
    paths = git(["-C", core, "ls-tree", "-r", "--name-only", full]).splitlines()
    owners = owned()
    missing, differing = [], []
    for path in paths:
        if path in owners:
            continue
        target = os.path.join(args.area, path)
        if not os.path.exists(target):
            missing.append(path)
            continue
        with open(target, "rb") as fh:
            if blob_id(fh.read()) != git(["-C", core, "rev-parse", f"{full}:{path}"]).strip():
                differing.append(path)

    for path in missing:
        print(f"MISSING   {path}: the core has it at {sha[:8]}, this repository does not")
    for path in differing:
        print(f"DRIFTED   {path}: this file is not the core's version at {sha[:8]}")
    if missing or differing:
        print(f"{len(missing) + len(differing)} core-owned file(s) disagree with core {sha[:8]}: "
              f"the README says this repository is at that commit and it is not")
        return 1
    print(f"ok      {len(paths) - len(owners & set(paths))} core-owned file(s) match core {sha[:8]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
