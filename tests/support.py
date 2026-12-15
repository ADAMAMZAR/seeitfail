"""Helpers shared by the tests: a guarded file, and a check that reads it.

The guard is a line in ``guard.txt``.  The check exits non-zero when that
line is broken, which is exactly how a failing test run looks to seeitfail.
"""

from __future__ import annotations

import dataclasses
import json
import pathlib
import sys

from seeitfail.spec import Mutation

GUARD = "limit = 3\nother = 1\n"
CHECK = (
    "import pathlib, sys\n"
    "text = pathlib.Path('guard.txt').read_text()\n"
    "sys.exit(0 if 'limit = 3' in text else 1)\n"
)


def guarded(folder: pathlib.Path, guard: str = GUARD) -> pathlib.Path:
    """Write the guarded file and its check into [folder]."""
    (folder / "guard.txt").write_text(guard, encoding="utf-8", newline="")
    (folder / "check.py").write_text(CHECK, encoding="utf-8")
    return folder


def mutation(
    name: str = "limit", old: str = "limit = 3", new: str = "limit = 4", **fields: object
) -> Mutation:
    """A mutation of guard.txt, checked by check.py unless [fields] say otherwise."""
    fields.setdefault("file", "guard.txt")
    fields.setdefault("cmd", (sys.executable, "check.py"))
    return Mutation(name=name, old=old, new=new, **fields)  # type: ignore[arg-type]


def write_spec(path: pathlib.Path, *mutations: Mutation | dict, **fields: object) -> pathlib.Path:
    """Write a spec file holding [mutations], with [fields] at its top level."""
    entries = []
    for item in mutations:
        if isinstance(item, Mutation):
            entry = {k: v for k, v in dataclasses.asdict(item).items() if v not in ("", None, ())}
            if isinstance(entry["cmd"], tuple):
                entry["cmd"] = list(entry["cmd"])
            if "expect" in entry:
                entry["expect"] = list(entry["expect"])
            item = entry
        entries.append(item)
    path.write_text(json.dumps({**fields, "mutations": entries}), encoding="utf-8")
    return path


def python(code: str) -> tuple[str, ...]:
    """A command that runs [code] with this Python."""
    return (sys.executable, "-c", code)
