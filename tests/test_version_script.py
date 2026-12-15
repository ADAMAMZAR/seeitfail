"""The release version: YEAR.MONTH from today or the VERSION file, PATCH counted from tags."""

from __future__ import annotations

import datetime
import importlib.util
import pathlib

import pytest

_PATH = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "version.py"
_SPEC = importlib.util.spec_from_file_location("release_version", _PATH)
assert _SPEC is not None and _SPEC.loader is not None
version = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(version)

_DECEMBER = datetime.date(2026, 12, 15)


def test_auto_takes_this_month_without_a_leading_zero():
    assert version.base("auto\n", _DECEMBER) == "2026.12"
    assert version.base("auto", datetime.date(2027, 1, 3)) == "2027.1"


def test_a_written_year_and_month_is_kept():
    assert version.base("2026.11", _DECEMBER) == "2026.11"


@pytest.mark.parametrize("text", ["2026.01", "2026.13", "26.1", "latest", ""])
def test_anything_else_is_refused(text):
    with pytest.raises(SystemExit):
        version.base(text, _DECEMBER)


def test_patch_counts_this_months_releases():
    assert version.next_version("2026.12", []) == "2026.12.0"
    tags = ["v2026.11.0", "v2026.11.1", "v2026.12.0", "v2026.12.1", "v2026.120.0", "other"]
    assert version.next_version("2026.12", tags) == "2026.12.2"
    assert version.next_version("2027.1", tags) == "2027.1.0"
