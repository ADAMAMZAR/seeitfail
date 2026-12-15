"""Finding the mutations anchored in a file (and where), and those that run a test file."""

from __future__ import annotations

import pathlib

from seeitfail import cli, find, spec

from support import write_spec


def _project(tmp_path: pathlib.Path) -> pathlib.Path:
    (tmp_path / "seeitfail").mkdir()
    (tmp_path / "server" / "cli").mkdir(parents=True)
    (tmp_path / "server" / "cli" / "run.py").write_bytes(
        b"def a():\r\n    return 1\r\n\r\ndef b():\r\n    return 2\r\n"
    )
    write_spec(
        tmp_path / "seeitfail" / "server_run.json",
        {"name": "a answers 0", "file": "cli/run.py", "old": "    return 1\n",
         "new": "    return 0\n", "cmd": ["python", "-m", "pytest", "tests/test_run.py"]},
        {"name": "b answers 0", "file": "cli/run.py", "old": "    return 2\n",
         "new": "    return 0\n", "cmd": "python -m pytest tests/test_other.py::test_b"},
        {"name": "gone", "file": "cli/run.py", "old": "    return 3\n",
         "new": "", "cmd": ["python", "-m", "pytest", "tests/test_run.py"],
         "expect": ["FAILED tests/test_run.py::test_three"]},
        root="server",
    )  # fmt: skip
    return tmp_path


def _specs(root: pathlib.Path) -> list[spec.Spec]:
    return [spec.load(path, root) for path in spec.find([], root)]


def test_each_mutation_in_a_file_with_the_line_its_anchor_is_on_now(tmp_path):
    root = _project(tmp_path)
    found = find.anchored_in(_specs(root), root / "server" / "cli" / "run.py")
    assert [(f.name, f.line) for f in found] == [
        ("a answers 0", 2),
        ("b answers 0", 5),
        ("gone", None),
    ]


def test_a_range_keeps_its_own_anchors_and_every_one_that_no_longer_applies(tmp_path):
    root = _project(tmp_path)
    found = find.anchored_in(_specs(root), root / "server" / "cli" / "run.py", (4, 6))
    assert [f.name for f in found] == ["b answers 0", "gone"]


def test_the_mutations_that_run_a_test_file_in_either_form_of_command(tmp_path):
    root = _project(tmp_path)
    run_py = find.running(_specs(root), root / "server" / "tests" / "test_run.py")
    other = find.running(_specs(root), root / "server" / "tests" / "test_other.py")
    assert [f.name for f in run_py] == ["a answers 0", "gone"]
    assert [f.name for f in other] == ["b answers 0"]


def test_find_fails_while_an_anchor_no_longer_applies(tmp_path, monkeypatch, capsys):
    root = _project(tmp_path)
    monkeypatch.chdir(root)
    assert cli.main(["find", "server/cli/run.py", "--root", str(root)]) == 1
    assert "no longer applies | gone" in capsys.readouterr().out
    assert cli.main(["find", "--runs", "server/tests/test_other.py", "--root", str(root)]) == 0
    assert "1 mutation runs" in capsys.readouterr().out


def test_find_needs_a_file_or_a_test_file_but_not_both(tmp_path, capsys):
    root = _project(tmp_path)
    assert cli.main(["find", "--root", str(root)]) == 2
    assert cli.main(["find", "x.py", "--runs", "y.py", "--root", str(root)]) == 2
    assert cli.main(["find", "x.py", "--lines", "9-2", "--root", str(root)]) == 2
    assert "first line comes after the last" in capsys.readouterr().err
