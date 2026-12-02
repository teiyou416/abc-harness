"""A kept task's raw output (record/raw/) is packed into record/raw.tar.gz when it ends; read_file and search_files
still reach it (docs/project-spec.md, "What each task saves")."""

from __future__ import annotations

import pytest
from doubles.fake_runner import FakeRunner

from abc_harness.execution import raw_archive
from abc_harness.execution.task import Task
from abc_harness.tools import HANDLERS, ToolContext, ToolError


def raw_task(tmp_path, name="earlier"):
    d = tmp_path / name
    for run_id, text in (("a__seed-1", "line 1\nline 2\n"), ("b__seed-1", "other\n")):
        (d / "raw" / run_id).mkdir(parents=True)
        (d / "raw" / run_id / "stdout.txt").write_text(text)
    return d


def test_pack_replaces_the_folder_with_one_archive_and_can_run_again(tmp_path):
    d = raw_task(tmp_path)
    assert raw_archive.pack(d) >= -1024  # tiny files may not shrink; large logs do
    assert raw_archive.packed(d) and not (d / "raw").exists()
    assert raw_archive.members(d) == ["raw/a__seed-1/stdout.txt", "raw/b__seed-1/stdout.txt"]
    assert raw_archive.read_member(d, "raw/a__seed-1/stdout.txt") == b"line 1\nline 2\n"
    assert raw_archive.read_member(d, "raw/a__seed-1/missing.txt") is None
    assert raw_archive.pack(d) == 0 and raw_archive.pack(tmp_path / "no-raw") == 0


def test_a_folder_left_beside_a_finished_archive_is_removed(tmp_path):
    d = raw_task(tmp_path)
    raw_archive.pack(d)
    (d / "raw" / "a__seed-1").mkdir(parents=True)  # a crash after the rename, before the folder went
    assert raw_archive.pack(d) == 0 and raw_archive.packed(d)


@pytest.fixture
def ctx(tmp_path):
    earlier = tmp_path / "session" / "01-earlier"
    raw_task(earlier, "record")
    raw_archive.pack(earlier / "record")
    task = Task(FakeRunner(), tmp_path / "runs")
    return ToolContext(task, ask=lambda q: "", review=lambda p: ("approve", ""), previous_tasks={"earlier": earlier})


def test_read_file_reads_a_packed_file_and_lists_a_packed_folder(ctx):
    text = HANDLERS["read_file"](ctx, {"path": "previous/earlier/record/raw/a__seed-1/stdout.txt", "offset": 2})
    assert text == "[previous/earlier/record/raw/a__seed-1/stdout.txt: lines 2-2 of 2]\nline 2"
    listing = HANDLERS["read_file"](ctx, {"path": "previous/earlier/record/raw"})
    assert listing.startswith("[previous/earlier/record/raw: folder in raw.tar.gz, 2 files]")
    assert "a__seed-1/stdout.txt" in listing
    with pytest.raises(ToolError, match="no readable file"):
        HANDLERS["read_file"](ctx, {"path": "previous/earlier/record/raw/a__seed-1/nothing.txt"})


def test_search_files_lists_a_packed_folder_and_refuses_to_search_its_text(ctx):
    listing = HANDLERS["search_files"](ctx, {"path": "previous/earlier/record/raw/b__seed-1"})
    assert listing == ("[1 files matching '*' in previous/earlier/record/raw.tar.gz under previous/earlier/record/raw/b__seed-1]\n"
                       "previous/earlier/record/raw/b__seed-1/stdout.txt")  # fmt: skip
    with pytest.raises(ToolError, match="packed in previous/earlier/record/raw.tar.gz"):
        HANDLERS["search_files"](ctx, {"path": "previous/earlier/record/raw", "pattern": "line"})
