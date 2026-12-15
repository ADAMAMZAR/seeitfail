"""The plain-text spec format: read into the same mutations as JSON, mistakes refused by line."""

from __future__ import annotations

import json
import sys

import pytest

from seeitfail import cli, spec
from seeitfail.spec import SpecError

from support import GUARD, guarded

_TEXT = """\
# Refunds, written as text.
about: who may refund, and how much
root: app

=== a refund needs approval
file: billing/refunds.py
cmd: pytest "tests/test refunds.py" -k approval
expect: FAILED tests/test_refunds.py::test_refund_needs_approval
expect: AssertionError
cwd: backend
timeout: 30
note: the guard callers rely on
--- old
    if not approved:
        raise RefundError("needs approval")
--- new
    if False:
        raise RefundError("needs approval")
--- end

=== the cap goes
file: billing/refunds.py
shell: cd backend && pytest -q
--- old
    if amount > paid:
--- new
--- end
"""

_JSON = {
    "about": "who may refund, and how much",
    "root": "app",
    "mutations": [
        {
            "name": "a refund needs approval",
            "file": "billing/refunds.py",
            "old": '    if not approved:\n        raise RefundError("needs approval")',
            "new": '    if False:\n        raise RefundError("needs approval")',
            "cmd": ["pytest", "tests/test refunds.py", "-k", "approval"],
            "expect": [
                "FAILED tests/test_refunds.py::test_refund_needs_approval",
                "AssertionError",
            ],
            "cwd": "backend",
            "timeout": 30,
            "note": "the guard callers rely on",
        },
        {
            "name": "the cap goes",
            "file": "billing/refunds.py",
            "old": "    if amount > paid:",
            "new": "",
            "cmd": "cd backend && pytest -q",
        },
    ],
}


def test_a_text_spec_reads_exactly_like_its_json(tmp_path):
    text = tmp_path / "refunds.txt"
    text.write_text(_TEXT, encoding="utf-8")
    as_json = tmp_path / "refunds.json"
    as_json.write_text(json.dumps(_JSON), encoding="utf-8")

    from_text = spec.load(text, tmp_path)
    from_json = spec.load(as_json, tmp_path)

    assert from_text.mutations == from_json.mutations
    assert (from_text.root, from_text.about) == (from_json.root, from_json.about)


def test_code_between_the_markers_is_kept_exactly(tmp_path):
    path = tmp_path / "s.txt"
    path.write_text(
        "=== x\nfile: f\ncmd: t\n--- old\n\tif a:\n\n  # kept\n=== kept too\n--- new\nb\n--- end\n",
        encoding="utf-8",
    )
    [only] = spec.load(path, tmp_path).mutations
    assert only.old == "\tif a:\n\n  # kept\n=== kept too"
    assert only.new == "b"


def test_backslashes_in_a_command_are_kept(tmp_path):
    path = tmp_path / "s.txt"
    path.write_text("=== x\nfile: f\ncmd: .\\gradlew.bat test\n--- old\na\n--- new\nb\n--- end\n")
    assert spec.load(path, tmp_path).mutations[0].cmd == (".\\gradlew.bat", "test")


def test_crlf_line_breaks_and_a_byte_order_mark_are_read(tmp_path):
    path = tmp_path / "s.txt"
    path.write_bytes(
        b"\xef\xbb\xbfabout: x\r\n=== x\r\nfile: f\r\ncmd: t\r\n"
        b"--- old\r\na\r\nb\r\n--- new\r\nc\r\n--- end\r\n"
    )
    loaded = spec.load(path, tmp_path)
    assert loaded.about == "x"
    assert loaded.mutations[0].old == "a\nb"


@pytest.mark.parametrize(
    ("text", "complaint"),
    [
        ("=== x\nfile: f\nexpects: y\n", 'line 3: "expects" is not a field here'),
        ("name: x\n", 'line 1: "name" is not a field here'),
        ("=== x\nfile: f\nfile: g\n", 'line 3: "file" is given twice'),
        ("=== x\nfile: f\ncmd: a\nshell: b\n", "line 4: a mutation has one command"),
        ("=== x\nfile: f\ncmd: say 'hi\n", "line 3: the command has a quote that is never closed"),
        (
            "=== x\nfile: f\ncmd: t\n=== y\n",
            'line 4: the mutation on line 1 has no "--- old" block',
        ),
        ("=== x\nfile: f\ncmd: t\n", 'line 1: this mutation has no "--- old" block'),
        (
            "=== x\nfile: f\ncmd: t\n--- old\na\n--- new\nb\n",
            'line 1: this mutation has no "--- end"',
        ),
        ("=== x\nfile: f\ncmd: t\n--- old\na\n--- end\n", 'line 6: "--- end" inside the old text'),
        ("=== x\n--- new\n", 'line 2: "--- new" with no "--- old" before it'),
        ("--- old\n", 'line 1: "--- old" must follow'),
        (
            "=== x\nfile: f\ncmd: t\n--- old\na\n--- new\nb\n--- end\nfile: g\n",
            'line 9: a field after "--- end"',
        ),
        ("about: x\njust words\n", "line 2: expected a field"),
        ("about: x\n", "at least one mutation"),
        ("=== x\nfile: f\ncmd: t\ntimeout: soon\n--- old\na\n--- new\nb\n--- end\n", '"timeout"'),
        ("=== x\nfile: f\n--- old\na\n--- new\nb\n--- end\n", 'has no "cmd"'),
    ],
    ids=[
        "unknown-field",
        "unknown-spec-field",
        "field-twice",
        "two-commands",
        "unclosed-quote",
        "no-old-block-before-next",
        "no-old-block-at-end",
        "no-end",
        "end-inside-old",
        "new-without-old",
        "old-without-mutation",
        "field-after-end",
        "not-a-field",
        "no-mutations",
        "timeout-not-number",
        "no-command",
    ],
)
def test_a_mistake_in_a_text_spec_is_refused_with_its_line(tmp_path, text, complaint):
    path = tmp_path / "s.txt"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(SpecError, match=complaint):
        spec.load(path, tmp_path)


def test_a_folder_holds_specs_in_both_formats(tmp_path):
    folder = tmp_path / "seeitfail"
    folder.mkdir()
    for name in ("a.txt", "b.json", "notes.md"):
        (folder / name).write_text("x", encoding="utf-8")
    assert [p.name for p in spec.find([], tmp_path)] == ["a.txt", "b.json"]


def test_a_text_spec_runs_end_to_end(tmp_path, capsys):
    root = guarded(tmp_path)
    (root / "limits.txt").write_text(
        "=== the limit is three\n"
        "file: guard.txt\n"
        f'cmd: "{sys.executable}" check.py\n'
        "--- old\nlimit = 3\n--- new\nlimit = 4\n--- end\n",
        encoding="utf-8",
    )
    assert cli.main(["run", str(root / "limits.txt"), "--root", str(root)]) == 0
    assert "CAUGHT the limit is three" in capsys.readouterr().out
    assert (root / "guard.txt").read_text() == GUARD
