"""Replacing one exact piece of text in a file, and putting the file back."""

from __future__ import annotations

import contextlib
import pathlib
import tempfile
from collections.abc import Iterator


class RestoreError(RuntimeError):
    """A file could not be put back the way it was."""


def mutated(original: bytes, old: str, new: str, where: str) -> tuple[bytes | None, str]:
    """The file's content with [old] replaced by [new], or None and the reason.

    [old] must appear exactly once: text found nowhere breaks nothing, and
    text found twice could break the wrong place.  Line breaks in [old] and
    [new] are written in the file's own style, so a spec written with LF
    line breaks also works on a checkout that has CRLF.  [where] names the
    file in the reason.
    """
    try:
        text = original.decode("utf-8")
    except UnicodeDecodeError:
        return None, f"{where} is not UTF-8 text"
    newline = "\r\n" if "\r\n" in text else "\n"
    old = old.replace("\r\n", "\n").replace("\n", newline)
    new = new.replace("\r\n", "\n").replace("\n", newline)
    count = text.count(old)
    if count == 0:
        return None, f'the "old" text is not in {where}'
    if count > 1:
        return None, f'the "old" text appears {count} times in {where}; it must appear exactly once'
    return text.replace(old, new).encode("utf-8"), ""


@contextlib.contextmanager
def applied(path: pathlib.Path, original: bytes, changed: bytes) -> Iterator[None]:
    """Write [changed] to [path] for the length of the block, then put [original] back.

    A copy of the original is also kept in the temp folder until the file has
    been read back and matches it byte for byte, so even a run that is killed
    outright leaves a way back.
    """
    with tempfile.NamedTemporaryFile(
        prefix="seeitfail-", suffix=f"-{path.name}", delete=False
    ) as handle:
        handle.write(original)
    backup = pathlib.Path(handle.name)
    try:
        path.write_bytes(changed)
        yield
    finally:
        problem = _restore(path, original, changed)
        if problem:
            raise RestoreError(
                f"{path} could not be put back ({problem}); its original content is in {backup}"
            )
        backup.unlink()


def _restore(path: pathlib.Path, original: bytes, changed: bytes) -> str:
    """Put [original] back in [path]: an empty string, or what went wrong.

    Only a file that still holds [changed] is written.  One that holds
    something else was saved during the run by an editor, a formatter or
    another program, and writing [original] over it would lose that edit, so
    it is left as it is.
    """
    try:
        now = path.read_bytes()
        if now == changed:
            path.write_bytes(original)
        elif now != original:
            return "something else changed it during the run, so it was left as it is"
        if path.read_bytes() != original:
            return "it reads back different"
    except OSError as exc:
        return exc.strerror or str(exc)
    return ""
