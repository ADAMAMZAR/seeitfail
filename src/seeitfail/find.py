"""Finding the mutations that depend on a file, or that run a test file.

Before code moves, for instance a function into a module of its own, it is
worth knowing which mutations are anchored in it: each one has to move with
the code, or ``seeitfail check`` will report it as no longer applying.
"""

from __future__ import annotations

import os
import pathlib
from collections.abc import Sequence
from dataclasses import dataclass

from seeitfail import runners
from seeitfail.spec import Spec


@dataclass(frozen=True)
class Found:
    """A mutation found by a search, and the spec it is in."""

    spec: pathlib.Path
    name: str
    line: int | None = None
    """For a mutation anchored in a file: the line its "old" text starts on
    now, or None when the text is no longer there exactly once."""


def anchored_in(
    specs: Sequence[Spec], target: pathlib.Path, lines: tuple[int, int] | None = None
) -> list[Found]:
    """The mutations whose "old" text is in [target], with the line it is on now.

    With [lines], only those anchored within that range of lines, and every
    one that no longer applies.
    """
    wanted = _same(target)
    text: str | None = None
    found = []
    for spec in specs:
        for mutation in spec.mutations:
            if _same(spec.root / mutation.file) != wanted:
                continue
            if text is None:
                text = _read(target)
            old = mutation.old.replace("\r\n", "\n")
            at = text.find(old) if text.count(old) == 1 else -1
            line = text[:at].count("\n") + 1 if at >= 0 else None
            if lines and line is not None and not lines[0] <= line <= lines[1]:
                continue
            found.append(Found(spec.path, mutation.name, line))
    return found


def running(specs: Sequence[Spec], test_file: pathlib.Path) -> list[Found]:
    """The mutations whose command names [test_file]."""
    wanted = _same(test_file)
    found = []
    for spec in specs:
        for mutation in spec.mutations:
            bases = (spec.root / mutation.cwd, spec.root)
            for word in runners.words(mutation.cmd):
                if word.startswith("-"):
                    continue
                # A pytest test id names its file before the first "::".
                path = word.split("::", 1)[0]
                if any(_same(base / path) == wanted for base in bases):
                    found.append(Found(spec.path, mutation.name))
                    break
    return found


def _same(path: pathlib.Path) -> str:
    """A form of [path] that equals another form of the same file."""
    return os.path.normcase(str(path.resolve()))


def _read(path: pathlib.Path) -> str:
    """The file's text with LF line breaks; empty when it is missing or not text,
    so that every mutation anchored in it reads as no longer applying."""
    try:
        return path.read_text(encoding="utf-8").replace("\r\n", "\n")
    except (OSError, UnicodeDecodeError):
        return ""
