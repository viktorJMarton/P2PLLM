"""Host prototype of a transactional pointer to two allowlisted synthetic compositions.

Not used by the app. Assumes a private directory and participating local writers.
Does not read or execute peer-supplied code or model artifacts.
"""

import hashlib
import os
from pathlib import Path
import sqlite3

from . import check_android_split_device as pinned


SCHEMA = """
CREATE TABLE IF NOT EXISTS pointer (
  id INTEGER PRIMARY KEY CHECK(id = 1),
  active TEXT NOT NULL CHECK(active IN ('a', 'b')),
  previous TEXT CHECK(previous IN ('a', 'b') AND previous <> active),
  generation INTEGER NOT NULL CHECK(generation >= 1)
);
CREATE TABLE IF NOT EXISTS journal (
  generation INTEGER PRIMARY KEY,
  operation TEXT NOT NULL CHECK(operation IN ('activate', 'rollback')),
  active TEXT NOT NULL CHECK(active IN ('a', 'b'))
);
"""


def name(arm):
    if arm not in ("a", "b"):
        raise ValueError("unapproved_synthetic_arm")
    return f"adapter-{arm}.ptd"


def checked(path, expected):
    size, digest = expected
    # The host lab protects against damaged bytes inside a private directory,
    # not a concurrent filesystem attacker or a compromised OS.
    if not path.is_file() or path.is_symlink() or path.stat().st_size != size:
        raise ValueError("synthetic_artifact_missing_or_wrong_size")
    with path.open("rb") as f:
        payload = f.read(size + 1)
    if len(payload) != size or hashlib.sha256(payload).hexdigest() != digest:
        raise ValueError("synthetic_artifact_digest_mismatch")
    return payload


def flush_directory(path):
    fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


class ActivationLab:
    def __init__(self, root):
        if os.name != "posix" or not hasattr(os, "O_DIRECTORY"):
            raise ValueError("posix_directory_sync_required")
        self.root = Path(root)
        if not self.root.is_dir() or self.root.is_symlink():
            raise ValueError("private_lab_directory_required")
        self.db = sqlite3.connect(self.root / "activation.sqlite", isolation_level=None)
        try:
            self.db.execute("PRAGMA journal_mode=DELETE")
            self.db.execute("PRAGMA synchronous=FULL")
            self.db.executescript(SCHEMA)
        except BaseException:
            self.db.close()
            raise

    def close(self):
        self.db.close()

    def record(self):
        return self.db.execute("SELECT active,previous,generation FROM pointer WHERE id=1").fetchone()

    def verify_composition(self, arm):
        for member in ("toy.pte", name(arm)):
            checked(self.root / member, pinned.FILES[member])

    def active(self):
        """Return the selected arm only after verifying its immutable pair."""
        state = self.record()
        if state is None:
            return None
        self.verify_composition(state[0])
        return state[0]

    def _after_publish(self, stage):
        """Overridden only by the local process-crash test worker."""

    def _stage(self, bundle, arm):
        files = ("toy.pte", name(arm))
        # Bind both sources before creating an immutable file or a pointer.
        verified = {f: checked(Path(bundle) / f, pinned.FILES[f]) for f in files}
        for filename, payload in verified.items():
            dest = self.root / filename
            partial = self.root / ("." + filename + ".partial")
            # A cooperating writer owns the SQLite transaction at this point.
            partial.unlink(missing_ok=True)
            if dest.exists() or dest.is_symlink():
                checked(dest, pinned.FILES[filename])
                continue
            with partial.open("xb") as f:
                f.write(payload)
                f.flush()
                os.fsync(f.fileno())
            self._after_publish("before_artifact_rename")
            os.replace(partial, dest)
        flush_directory(self.root)
        self.verify_composition(arm)
        self._after_publish("durable_artifacts")

    def _change(self, operation, arm=None, bundle=None):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            prior = self.record()
            if prior is not None:
                self.verify_composition(prior[0])
            if operation == "rollback":
                if prior is None or prior[1] is None:
                    raise ValueError("no_verified_previous_composition")
                arm = prior[1]
                self.verify_composition(arm)
            else:
                name(arm)
                self._stage(bundle, arm)
                if prior is not None and arm == prior[0]:
                    self.db.execute("COMMIT")
                    return
            previous = prior[0] if prior is not None else None
            generation = prior[2] + 1 if prior is not None else 1
            self.db.execute(
                "INSERT INTO pointer VALUES(1,?,?,?) ON CONFLICT(id) DO UPDATE SET "
                "active=excluded.active,previous=excluded.previous,generation=excluded.generation",
                (arm, previous, generation),
            )
            self.db.execute("INSERT INTO journal VALUES(?,?,?)", (generation, operation, arm))
            self._after_publish("before_commit")
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise
        self._after_publish("after_commit")

    def activate(self, bundle, arm):
        self._change("activate", arm, bundle)

    def rollback(self):
        self._change("rollback")
