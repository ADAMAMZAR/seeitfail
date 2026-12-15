"""Changing one exact piece of text, and putting the file back whatever happens."""

from __future__ import annotations

import pathlib
import tempfile

import pytest

from seeitfail import edit


@pytest.fixture
def temp_folder(tmp_path: pathlib.Path, monkeypatch: pytest.MonkeyPatch) -> pathlib.Path:
    """A temp folder of the test's own, so a copy left behind is cleaned up with it."""
    folder = tmp_path / "temp"
    folder.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(folder))
    return folder


def test_the_old_text_is_replaced_once_in_the_files_own_line_breaks():
    changed, why = edit.mutated(b"a\r\nb\r\n", "a\nb", "a\nc", "f")
    assert (changed, why) == (b"a\r\nc\r\n", "")


def test_old_text_found_twice_or_nowhere_is_refused():
    assert edit.mutated(b"x x", "x", "y", "f.py") == (
        None,
        'the "old" text appears 2 times in f.py; it must appear exactly once',
    )
    assert edit.mutated(b"x", "z", "y", "f.py") == (None, 'the "old" text is not in f.py')


def test_a_file_that_is_not_text_is_refused():
    assert edit.mutated(b"\xff\xfe\x00", "a", "b", "f.bin") == (None, "f.bin is not UTF-8 text")


def test_the_file_is_put_back_when_the_run_raises(tmp_path, temp_folder):
    path = tmp_path / "f.txt"
    path.write_bytes(b"original")
    with pytest.raises(KeyboardInterrupt), edit.applied(path, b"original", b"changed"):
        assert path.read_bytes() == b"changed"
        raise KeyboardInterrupt
    assert path.read_bytes() == b"original"


def test_a_file_something_else_saved_during_the_run_is_left_as_it_is(tmp_path, temp_folder):
    path = tmp_path / "f.txt"
    path.write_bytes(b"original")
    with (
        pytest.raises(edit.RestoreError, match="something else changed it"),
        edit.applied(path, b"original", b"changed"),
    ):
        path.write_bytes(b"an editor's save")
    assert path.read_bytes() == b"an editor's save"
    copies = list(temp_folder.glob("seeitfail-*"))
    assert len(copies) == 1
    assert copies[0].read_bytes() == b"original"


def test_a_file_already_back_as_it_was_is_left_alone(tmp_path, temp_folder):
    path = tmp_path / "f.txt"
    path.write_bytes(b"original")
    with edit.applied(path, b"original", b"changed"):
        path.write_bytes(b"original")
    assert path.read_bytes() == b"original"
    assert list(temp_folder.glob("seeitfail-*")) == []


def test_the_copy_is_removed_once_the_file_is_back(tmp_path, temp_folder):
    path = tmp_path / "f.txt"
    path.write_bytes(b"original")
    with edit.applied(path, b"original", b"changed"):
        assert len(list(temp_folder.glob("seeitfail-*"))) == 1
    assert list(temp_folder.glob("seeitfail-*")) == []
