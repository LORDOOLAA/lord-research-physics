"""The two fleet scripts, tested on fixtures rather than on the fleet itself.

The sync guard exists because a sync overwrote eleven area READMEs and nothing
stopped it. The test builds a core with a README change in the range and an area
that owns its README, runs the sync, and asserts it refuses, names the file and
writes nothing - including the files in the same range that it would have been
allowed to write. The drift check is tested both ways: a tree that matches the
commit its README names, and one that does not.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SYNC = HERE / "scripts" / "sync_area.py"
DRIFT = HERE / "scripts" / "check_drift.py"


def git(args, cwd):
    return subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)


def commit(cwd, message):
    git(["-c", "user.name=test", "-c", "user.email=test@example.com",
         "commit", "-q", "-am", message], cwd)
    return git(["rev-parse", "HEAD"], cwd).stdout.strip()


class SyncGuardTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.core = root / "core"
        self.area = root / "area"
        self.core.mkdir()
        self.area.mkdir()
        git(["init", "-q", "."], self.core)
        (self.core / "README.md").write_text("core front page\n")
        (self.core / "shared.md").write_text("one\n")
        git(["add", "-A"], self.core)
        self.first = commit(self.core, "first")
        self.readme = (f"# area front page\n\nThe lifecycle skills are the shared pipeline "
                       f"at core commit `{self.first}`.\n\nNothing else on this page changes.\n")
        (self.area / "README.md").write_text(self.readme)

    def tearDown(self):
        self.tmp.cleanup()

    def run_sync(self, to_sha):
        return subprocess.run([sys.executable, str(SYNC), "--core", str(self.core),
                               "--from", self.first, "--to", to_sha, "--area", str(self.area)],
                              capture_output=True, text=True)

    def test_a_range_that_touches_the_core_readme_carries_the_rest_and_skips_it(self):
        (self.core / "README.md").write_text("core front page, updated\n")
        (self.core / "shared.md").write_text("two\n")
        (self.core / "new.md").write_text("new\n")
        git(["add", "-A"], self.core)
        second = commit(self.core, "second")

        result = self.run_sync(second)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("plan    skip   README.md: the area owns this file", result.stdout)
        self.assertEqual((self.area / "shared.md").read_text(), "two\n",
                         "the ordinary file in the range was not carried")
        self.assertTrue((self.area / "new.md").exists(),
                        "the new file in the range was not carried")
        after = (self.area / "README.md").read_text()
        self.assertIn(f"at core commit `{second}`", after)
        self.assertEqual(after.replace(f"`{second}`", f"`{self.first}`"), self.readme,
                         "the sync changed something in the README besides the core commit")

    def test_a_range_touching_an_unnamed_workflow_refuses_and_writes_nothing(self):
        (self.core / ".github" / "workflows").mkdir(parents=True)
        (self.core / ".github" / "workflows" / "deploy.yml").write_text("name: deploy\n")
        (self.core / "shared.md").write_text("two\n")
        git(["add", "-A"], self.core)
        second = commit(self.core, "other workflow")
        before = {p: (self.area / p).read_bytes() for p in ["README.md"] if (self.area / p).exists()}

        result = self.run_sync(second)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("REFUSED .github/workflows/deploy.yml", result.stdout)
        self.assertIn("core-workflows.txt does not name it", result.stdout)
        self.assertIn("nothing was written", result.stdout)
        # the plan is printed in full before anything is written
        self.assertIn("plan    write  shared.md", result.stdout)
        self.assertIn("plan    refuse .github/workflows/deploy.yml", result.stdout)
        self.assertFalse((self.area / ".github").exists(),
                         "the sync wrote into .github/ for a range it had refused")
        self.assertFalse((self.area / "shared.md").exists(),
                         "the sync wrote an ordinary file from a refused range")
        for path, data in before.items():
            self.assertEqual((self.area / path).read_bytes(), data)

    def test_a_sync_that_touches_only_core_owned_files_writes_them(self):
        (self.core / "shared.md").write_text("two\n")
        git(["add", "-A"], self.core)
        second = commit(self.core, "second")

        result = self.run_sync(second)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.area / "shared.md").read_text(), "two\n")

    def test_the_core_commit_line_is_updated_and_nothing_else_changes(self):
        (self.core / "shared.md").write_text("two\n")
        git(["add", "-A"], self.core)
        second = commit(self.core, "second")

        result = self.run_sync(second)

        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        after = (self.area / "README.md").read_text()
        self.assertIn(f"at core commit `{second}`", after)
        # the whole file, with the one line put back as it was, is byte-identical
        restored = after.replace(f"`{second}`", f"`{self.first}`")
        self.assertEqual(restored, self.readme,
                         "the sync changed something in the README besides the core commit")

    def test_a_readme_without_the_core_commit_line_is_refused_and_named(self):
        (self.area / "README.md").write_text("a front page with no core commit on it\n")
        (self.core / "shared.md").write_text("two\n")
        git(["add", "-A"], self.core)
        second = commit(self.core, "second")

        result = self.run_sync(second)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("REFUSED README.md", result.stdout)
        self.assertIn("no", result.stdout.lower())
        self.assertFalse((self.area / "shared.md").exists(),
                         "the sync wrote files for a README it refused")
        self.assertEqual((self.area / "README.md").read_text(),
                         "a front page with no core commit on it\n")

    def test_a_readme_naming_a_different_commit_is_refused(self):
        (self.area / "README.md").write_text(f"at core commit `{'0' * 40}`\n")
        (self.core / "shared.md").write_text("two\n")
        git(["add", "-A"], self.core)
        second = commit(self.core, "second")

        result = self.run_sync(second)

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("REFUSED README.md", result.stdout)
        self.assertIn("not where the sync thinks it is", result.stdout)

    def test_a_range_that_changes_the_allowed_workflow_carries_it(self):
        (self.core / ".github" / "workflows").mkdir(parents=True)
        (self.core / ".github" / "workflows" / "checks.yml").write_text("name: checks\n")
        git(["add", "-A"], self.core)
        second = commit(self.core, "workflow")
        result = self.run_sync(second)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.area / ".github" / "workflows" / "checks.yml").read_text(),
                         "name: checks\n")
        self.assertIn(f"at core commit `{second}`", (self.area / "README.md").read_text())

    def test_a_range_that_changes_another_workflow_is_refused_and_named(self):
        (self.core / ".github" / "workflows").mkdir(parents=True)
        (self.core / ".github" / "workflows" / "deploy.yml").write_text("name: deploy\n")
        (self.core / "shared.md").write_text("two\n")
        git(["add", "-A"], self.core)
        second = commit(self.core, "other workflow")
        result = self.run_sync(second)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("REFUSED .github/workflows/deploy.yml", result.stdout)
        self.assertIn("core-workflows.txt does not name it", result.stdout)
        self.assertFalse((self.area / ".github").exists(),
                         "the sync wrote into .github/ for a range it had refused")
        self.assertFalse((self.area / "shared.md").exists(),
                         "the sync wrote part of a refused range")


class DriftCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.core = root / "core"
        self.area = root / "area"
        self.core.mkdir()
        self.area.mkdir()
        git(["init", "-q", "."], self.core)
        (self.core / "shared.md").write_text("one\n")
        git(["add", "-A"], self.core)
        self.sha = commit(self.core, "first")
        (self.area / "shared.md").write_text("one\n")

    def tearDown(self):
        self.tmp.cleanup()

    def run_drift(self):
        return subprocess.run([sys.executable, str(DRIFT), "--area", str(self.area),
                               "--core-dir", str(self.core)], capture_output=True, text=True)

    def test_a_tree_that_matches_the_commit_its_readme_names_passes(self):
        (self.area / "README.md").write_text(f"at core commit `{self.sha}`\n")
        result = self.run_drift()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("core-owned file(s) match", result.stdout)

    def test_a_file_that_is_not_the_cores_version_fails_and_is_named(self):
        (self.area / "README.md").write_text(f"at core commit `{self.sha}`\n")
        (self.area / "shared.md").write_text("edited locally\n")
        result = self.run_drift()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("DRIFTED   shared.md", result.stdout)

    def test_a_core_file_missing_from_the_area_fails(self):
        (self.core / "added.md").write_text("later\n")
        git(["add", "-A"], self.core)
        later = commit(self.core, "later")
        (self.area / "README.md").write_text(f"at core commit `{later}`\n")
        result = self.run_drift()
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("MISSING   added.md", result.stdout)

    def test_a_readme_that_names_no_core_commit_is_not_an_area(self):
        (self.area / "README.md").write_text("a front page with no core commit\n")
        result = self.run_drift()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("names no core commit", result.stdout)


class DriftFetchTests(unittest.TestCase):
    """The fetch path, exercised against a bare repository rather than the network."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.core = root / "core"
        self.bare = root / "core.git"
        self.area = root / "area"
        self.core.mkdir()
        self.area.mkdir()
        git(["init", "-q", "."], self.core)
        (self.core / "shared.md").write_text("one\n")
        git(["add", "-A"], self.core)
        self.sha = commit(self.core, "first")
        git(["clone", "-q", "--bare", str(self.core), str(self.bare)], root)
        (self.area / "shared.md").write_text("one\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_core_is_fetched_when_it_is_given_as_a_url(self):
        (self.area / "README.md").write_text(f"at core commit `{self.sha}`\n")
        result = subprocess.run([sys.executable, str(DRIFT), "--area", str(self.area),
                                 "--core-url", str(self.bare)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("core-owned file(s) match", result.stdout)

    def test_a_commit_the_core_does_not_have_is_an_error_not_a_pass(self):
        (self.area / "README.md").write_text("at core commit `" + "0" * 40 + "`\n")
        result = subprocess.run([sys.executable, str(DRIFT), "--area", str(self.area),
                                 "--core-url", str(self.bare)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertIn("has no commit", result.stderr)


if __name__ == "__main__":
    unittest.main()
