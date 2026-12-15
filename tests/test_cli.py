"""The command line: several specs at once, the summary, and the exit status."""

from __future__ import annotations

import pytest

from seeitfail import __version__, cli

from support import guarded, mutation, write_spec


def test_several_specs_are_run_and_summed_up(tmp_path, capsys):
    root = guarded(tmp_path)
    caught = write_spec(root / "a.json", mutation("limit"))
    missed = write_spec(root / "b.json", mutation("other", "other = 1", "other = 2"))

    assert cli.main(["run", str(caught), str(missed), "--root", str(root)]) == 1

    out = capsys.readouterr().out
    assert "  CAUGHT limit" in out
    assert "  MISSED other" in out
    assert "a.json  1 of 1 caught" in out
    assert "b.json  0 of 1 caught\n    MISSED other" in out
    assert out.rstrip().endswith("1 of 2 caught")


def test_only_runs_the_mutations_it_names(tmp_path, capsys):
    root = guarded(tmp_path)
    path = write_spec(
        root / "a.json", mutation("limit"), mutation("other", "other = 1", "other = 2")
    )
    assert cli.main(["run", str(path), "--root", str(root), "--only", "lim"]) == 0
    assert "1 of 1 caught" in capsys.readouterr().out
    assert cli.main(["run", str(path), "--root", str(root), "--only", "nothing"]) == 2
    assert 'no mutation\'s name contains "nothing"' in capsys.readouterr().err


def test_list_prints_the_names(tmp_path, capsys):
    path = write_spec(tmp_path / "a.json", mutation("first"), mutation("second", "other = 1", "x"))
    assert cli.main(["list", str(path), "--root", str(tmp_path)]) == 0
    assert capsys.readouterr().out.splitlines() == ["first", "second"]


def test_check_lists_only_the_stale_mutations_unless_asked(tmp_path, capsys):
    root = guarded(tmp_path)
    path = write_spec(root / "a.json", mutation("fresh"), mutation("stale", "limit = 9", "x"))
    assert cli.main(["check", str(path), "--root", str(root)]) == 1
    out = capsys.readouterr().out
    assert 'STALE stale: the "old" text is not in guard.txt' in out
    assert "ok fresh" not in out
    assert "1 of 2 mutations up to date" in out
    cli.main(["check", str(path), "--root", str(root), "--verbose"])
    assert "ok fresh" in capsys.readouterr().out


def test_a_missing_spec_is_an_error_not_a_pass(tmp_path, capsys):
    assert cli.main(["check", str(tmp_path / "missing.json"), "--root", str(tmp_path)]) == 2
    assert "cannot read" in capsys.readouterr().err


def test_the_version(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["--version"])
    assert exit_info.value.code == 0
    assert capsys.readouterr().out.strip() == f"seeitfail {__version__}"


def test_a_command_is_required(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main([])
    assert exit_info.value.code == 2
