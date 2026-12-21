import pytest

from sec_snapshot_test.core import SnapshotStore


def test_rejects_dotfile_traversal_and_symlink_snapshots(tmp_path):
    store = SnapshotStore(tmp_path / "snaps")
    with pytest.raises(ValueError):
        store.assert_snapshot("..", "bad")
    with pytest.raises(ValueError):
        store.assert_snapshot("...", "bad")

    outside = tmp_path / "outside.txt"
    outside.write_text("original")
    (tmp_path / "snaps" / "evil.snap").symlink_to(outside)
    with pytest.raises(ValueError):
        store.assert_snapshot("evil", "overwritten", update=True)
    assert outside.read_text() == "original"
