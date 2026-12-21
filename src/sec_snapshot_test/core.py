"""Golden snapshot assertions with unified diffs and update mode."""

from __future__ import annotations

import difflib
import json
from pathlib import Path


class SnapshotMismatch(AssertionError):
    pass


def serialize(value):
    if isinstance(value, str):
        return value if value.endswith("\n") else value + "\n"
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def unified_diff(expected, actual, fromfile="snapshot", tofile="actual"):
    return "".join(
        difflib.unified_diff(
            expected.splitlines(keepends=True),
            actual.splitlines(keepends=True),
            fromfile=fromfile,
            tofile=tofile,
        )
    )


class SnapshotStore:
    def __init__(self, directory):
        self.dir = Path(directory)
        self.dir.mkdir(parents=True, exist_ok=True)

    def _path(self, name):
        safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in str(name))
        safe = safe.lstrip(".")
        if not safe or ".." in safe:
            raise ValueError(f"invalid snapshot name: {name}")
        base = self.dir.resolve()
        candidate = self.dir / f"{safe}.snap"
        if candidate.is_symlink():
            raise ValueError(f"refusing to use symlink snapshot: {name}")
        resolved = candidate.resolve()
        if resolved.parent != base:
            raise ValueError(f"snapshot path escapes store directory: {name}")
        return candidate

    def assert_snapshot(self, name, value, update=False):
        text = serialize(value)
        path = self._path(name)
        if update or not path.exists():
            path.write_text(text, encoding="utf-8")
            return {"name": name, "status": "written" if update else "created", "path": str(path)}
        expected = path.read_text(encoding="utf-8")
        if expected == text:
            return {"name": name, "status": "matched", "path": str(path)}
        diff = unified_diff(expected, text, fromfile=f"{name}.snap", tofile="actual")
        raise SnapshotMismatch(f"snapshot mismatch for {name}:\n{diff}")

    def read(self, name):
        path = self._path(name)
        return path.read_text(encoding="utf-8") if path.exists() else None

    def list_snapshots(self):
        return sorted(p.stem for p in self.dir.glob("*.snap") if not p.is_symlink())
