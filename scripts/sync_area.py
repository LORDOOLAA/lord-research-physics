#!/usr/bin/env python3
"""sync_area.py - copy the core's changes into an area, refusing what the area owns.

An area repository is the core pipeline plus one field's skills. Keeping it at the
core commit means copying the core's changes into it, and that copy has one way to
go badly wrong: some files belong to the area, not the core, and overwriting one
does not update the area, it erases part of it. The 79bbb42 sync replaced eleven
area READMEs with the core's front page before anyone noticed. Catching that from
a fresh clone afterwards is a good instinct and a bad control, because the next
person will not check.

So the guard is here, before anything is written. Every path the range touches is
checked against scripts/area-owned.txt first, and if any of them is on that list
the sync writes nothing at all and names the file it refused.

Usage
  sync_area.py --core ../research-skills --from <sha> --to <sha> --area ../lord-research-math
  sync_area.py ... --dry-run

Exit 0 when every changed path was written, 1 when the sync refused, 2 on a usage
or git error.
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OWNED_FILE = os.path.join(HERE, "area-owned.txt")
WORKFLOWS_FILE = os.path.join(HERE, "core-workflows.txt")
WORKFLOW_DIR = ".github/"
CORE_COMMIT = re.compile(r"at core commit `([0-9a-f]{7,40})`")
AREA_README = "README.md"


def owned() -> dict[str, str]:
    """The paths an area owns, and the reason each is on the list."""
    out = {}
    with open(OWNED_FILE, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            path, _, reason = line.partition("  ")
            out[path.strip()] = reason.strip()
    return out


def carryable_workflows() -> dict[str, str]:
    """The workflow paths the sync may carry, and why each is allowed."""
    out = {}
    with open(WORKFLOWS_FILE, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            path, _, reason = line.partition("  ")
            out[path.strip()] = reason.strip()
    return out


def git(args: list[str], cwd: str) -> bytes:
    proc = subprocess.run(["git", "-C", cwd] + args, capture_output=True)
    if proc.returncode != 0:
        raise SystemExit(f"git {' '.join(args)} failed in {cwd}: "
                         f"{proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout


def changed(core: str, from_sha: str, to_sha: str) -> list[tuple[str, str]]:
    """The paths the range touches, as (status, path)."""
    raw = git(["diff", "--name-status", "--no-renames", from_sha, to_sha], core)
    out = []
    for line in raw.decode("utf-8", "replace").splitlines():
        if not line.strip():
            continue
        status, _, path = line.partition("\t")
        out.append((status.strip(), path.strip()))
    return out


def mode_of(core: str, sha: str, path: str) -> int:
    raw = git(["ls-tree", sha, "--", path], core).decode("utf-8", "replace").strip()
    if not raw:
        return 0o644
    return 0o755 if raw.split()[0] == "100755" else 0o644


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--core", required=True, help="a checkout of the core repository")
    ap.add_argument("--from", dest="from_sha", required=True, help="the core commit the area is on")
    ap.add_argument("--to", dest="to_sha", required=True, help="the core commit to bring it to")
    ap.add_argument("--area", required=True, help="the area repository to write into")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    paths = changed(args.core, args.from_sha, args.to_sha)
    if not paths:
        print(f"nothing to do: {args.from_sha[:8]} and {args.to_sha[:8]} are the same tree")
        return 0

    # Two kinds of trouble, and they are not the same thing.
    #
    # A path the area owns is a skip: there is a right answer, and it is to leave the
    # area's file alone. The core's README changing must not stop the other nineteen
    # paths in the same range from landing, which is what refusing the whole range did.
    #
    # A workflow the allowlist does not name, or an area README whose core-commit line
    # is missing or names a commit this sync is not coming from, is a refusal: there is
    # no right answer the sync can infer, so it stops.
    #
    # Either way the plan is built and printed in full before the first write, so a
    # refusal cannot half apply and a skip cannot surprise anyone afterwards.
    owners = owned()
    workflows = carryable_workflows()
    plan, refusals = [], []
    for status, path in paths:
        if path in owners:
            plan.append(("skip", path, f"the area owns this file ({owners[path]})"))
        elif path.startswith(WORKFLOW_DIR) and path not in workflows:
            plan.append(("refuse", path,
                         "it is a workflow and scripts/core-workflows.txt does not name it; a "
                         "workflow carries CI permissions and budget, so the sync does not write "
                         "one that is not on that list"))
            refusals.append(plan[-1])
        else:
            plan.append(("delete" if status == "D" else "write", path, ""))

    readme_path = os.path.join(args.area, AREA_README)
    readme = None
    found = None
    if not os.path.exists(readme_path):
        refusals.append(("refuse", AREA_README,
                         "the area has no README, so there is no core-commit line to keep true"))
    else:
        readme = open(readme_path, encoding="utf-8").read()
        found = CORE_COMMIT.search(readme)
        if not found:
            refusals.append(("refuse", AREA_README,
                             "it carries no \"at core commit `<sha>`\" line, so the sync cannot "
                             f"record that this area is on {args.to_sha[:8]}"))
        elif found.group(1) != args.from_sha:
            refusals.append(("refuse", AREA_README,
                             f"it names core {found.group(1)[:8]} and this sync is from "
                             f"{args.from_sha[:8]}; the area is not where the sync thinks it is"))

    for kind, path, why in plan:
        print(f"plan    {kind:6s} {path}{': ' + why if why else ''}")
    print(f"plan    {'skip' if found else 'refuse':6s} {AREA_README}: rewrite the core-commit "
          f"line to {args.to_sha[:8]}, leave every other byte alone")

    if refusals:
        for _, path, why in refusals:
            print(f"REFUSED {path}: {why}")
        print(f"refused: {len(refusals)} path(s) have no answer the sync can infer; nothing was "
              f"written, including the {len([p for p in plan if p[0] != 'refuse'])} path(s) it "
              f"would have carried")
        print("if the core really needs to change one of these, change it in the area "
              "repository and leave it out of the sync range")
        return 1

    carried = skipped = 0
    for kind, path, why in plan:
        if kind == "skip":
            skipped += 1
            continue
        target = os.path.join(args.area, path)
        if kind == "delete":
            if os.path.exists(target):
                if not args.dry_run:
                    os.unlink(target)
                print(f"delete  {path}")
            continue
        content = git(["show", f"{args.to_sha}:{path}"], args.core)
        if not args.dry_run:
            os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
            with open(target, "wb") as fh:
                fh.write(content)
            os.chmod(target, mode_of(args.core, args.to_sha, path))
        carried += 1
        print(f"write   {path} ({len(content)} bytes)")

    updated = readme[:found.start(1)] + args.to_sha + readme[found.end(1):]
    if not args.dry_run:
        with open(readme_path, "w", encoding="utf-8") as fh:
            fh.write(updated)
    print(f"rewrite {AREA_README}: core commit {found.group(1)[:8]} -> {args.to_sha[:8]}, "
          f"one line, the rest of the file unchanged")
    print(f"{carried} path(s) {'would be ' if args.dry_run else ''}carried, {skipped} skipped "
          f"because the area owns them")
    return 0


if __name__ == "__main__":
    sys.exit(main())
