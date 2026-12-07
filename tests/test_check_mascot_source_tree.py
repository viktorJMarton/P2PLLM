from pathlib import Path
import subprocess
import tempfile
import unittest

from tools import check_mascot_source_tree as check


def git(path, *args):
    return subprocess.check_output(
        ["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
         "-C", str(path), *args], stderr=subprocess.PIPE, text=True,
    ).strip()


def init(path):
    path.mkdir(parents=True, exist_ok=True)
    git(path, "init", "--quiet")
    (path / "tracked").write_text("public test fixture\n")
    (path / ".gitignore").write_text("*.bin\n")
    git(path, "add", ".")
    git(path, "commit", "-qm", "fixture")
    return git(path, "rev-parse", "HEAD")


def link(path, name, child):
    git(path, "update-index", "--add", "--cacheinfo", f"160000,{child},{name}")
    git(path, "commit", "-qm", f"link {name}")
    return git(path, "rev-parse", "HEAD")


class MascotClosureTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()/"root"
        self.child = self.root/"deps"/"child"
        self.nested = self.child/"nested"
        init(self.root)
        init(self.child)
        self.nested_sha = init(self.nested)
        self.child_sha = link(self.child, "nested", self.nested_sha)
        self.root_sha = link(self.root, "deps/child", self.child_sha)

    def test_exact_recursive_pins(self):
        observed = check.scan(self.root, self.root_sha)
        self.assertEqual(list(observed), [".", "deps/child", "deps/child/nested"])
        self.assertEqual(observed["deps/child"]["commit"], self.child_sha)
        self.assertEqual(observed["deps/child/nested"],
                         {"commit": self.nested_sha, "tree": git(self.nested, "rev-parse", "HEAD^{tree}")})
        with self.assertRaisesRegex(ValueError, "exceeds"):
            check.scan(self.root, self.root_sha, limit=2)

    def test_clean_git_but_wrong_nested_pin(self):
        (self.nested / "tracked").write_text("another exact Git commit\n")
        git(self.nested, "commit", "-qam", "changed")
        with self.assertRaisesRegex(ValueError, "differs from parent"):
            check.scan(self.root, self.root_sha)

    def test_missing_nested_worktree_uses_no_parent_fallback(self):
        (self.nested / ".git").rename(self.nested.parent / "backup-git")
        with self.assertRaisesRegex(ValueError, "missing standalone|not pristine"):
            check.scan(self.root, self.root_sha)

    def test_rejects_tracked_untracked_and_ignored_build_inputs(self):
        for name in ("local.txt", "artifact.bin"):
            path = self.nested / name
            path.write_text("contamination\n")
            with self.assertRaisesRegex(ValueError, "not pristine"):
                check.scan(self.root, self.root_sha)
            path.unlink()
        (self.child / "tracked").write_text("locally changed\n")
        with self.assertRaisesRegex(ValueError, "not pristine"):
            check.scan(self.root, self.root_sha)


if __name__ == "__main__":
    unittest.main()
