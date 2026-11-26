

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
