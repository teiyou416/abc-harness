"""Workspace helpers: diffs and the export cache."""

from __future__ import annotations

import pytest

from abc_harness.simulators import SIMULATORS


def test_one_diff_writer_handles_text_added_removed_and_binary_files(tmp_path):
    from abc_harness.execution.workspace import write_diff

    before, after = tmp_path / "before", tmp_path / "after"
    before.mkdir()
    after.mkdir()
    (before / "Main.py").write_text("x = 1\n")
    (after / "Main.py").write_text("x = 2\n")
    (after / "New.py").write_text("added\n")
    (before / "Old.py").write_text("removed\n")
    (before / "data.xlsx").write_bytes(b"PK\x03\x04\xff\xfe")
    (after / "data.xlsx").write_bytes(b"PK\x03\x04\xff\x00")
    dest = tmp_path / "changes" / "edits.diff"
    write_diff(before, after, ["Main.py", "New.py", "Old.py", "data.xlsx"], dest)
    diff = dest.read_text(encoding="utf-8")
    assert "-x = 1\n+x = 2\n" in diff and "+added\n" in diff and "-removed\n" in diff
    assert "Binary files a/src/data.xlsx and b/src/data.xlsx differ\n" in diff and "�" not in diff


def test_an_export_is_taken_from_the_cache_while_the_entry_matches_its_hash(tmp_path):
    from doubles.fake_runner import FakeRunner

    from abc_harness.execution.workspace import cached_export, tree_sha256

    runner = FakeRunner()
    image = runner.image_info(SIMULATORS["simblock"].image_tag)["image_id"]
    path = SIMULATORS["simblock"].source_path_in_image
    cache = tmp_path / "cache"
    cached_export(runner, cache, image, path, tmp_path / "first")
    cached_export(runner, cache, image, path, tmp_path / "second")
    assert runner.exports == [path]
    assert tree_sha256(tmp_path / "second") == tree_sha256(tmp_path / "first")

    # a changed entry is never handed out; the source is exported again
    changed = next(p for p in cache.glob("*/*/tree/**/*") if p.is_file())
    changed.write_text("tampered\n")
    cached_export(runner, cache, image, path, tmp_path / "third")
    assert runner.exports == [path, path]
    assert tree_sha256(tmp_path / "third") == tree_sha256(tmp_path / "first")

    # another image ID is another entry
    rebuilt = runner.rebuild(SIMULATORS["simblock"].image_tag)
    cached_export(runner, cache, rebuilt, path, tmp_path / "fourth")
    assert runner.exports == [path, path, path]


def test_a_failed_export_leaves_no_cache_entry(tmp_path):
    from doubles.fake_runner import FakeRunner

    from abc_harness.execution.runner import RunnerError
    from abc_harness.execution.workspace import cached_export

    class Missing(FakeRunner):
        def export(self, image, image_path, dest):
            self.exports.append(image_path)
            raise RunnerError("no such file")

    runner, cache = Missing(), tmp_path / "cache"
    for _ in range(2):
        with pytest.raises(RunnerError):
            cached_export(runner, cache, "sha256:abc", "/opt/abc-harness/versions.txt", tmp_path / "v.txt")
    assert len(runner.exports) == 2
    assert not [p for p in cache.rglob("*") if p.is_file()]
