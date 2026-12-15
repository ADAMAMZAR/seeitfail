"""Work out the version of the next release.

A version is YEAR.MONTH.PATCH, such as 2026.12.0.  YEAR.MONTH is today's, in
UTC, while the VERSION file says ``auto``; a YEAR.MONTH written there instead
fixes it.  PATCH counts the releases already tagged with that YEAR.MONTH, so it
starts again at 0 each month.  Nobody types a version number: the release
workflow runs this.

    python scripts/version.py                  print the next version
    python scripts/version.py --write          and write it into the package
    python scripts/version.py --github-output  and pass it to later workflow steps
"""

from __future__ import annotations

import argparse
import datetime
import os
import pathlib
import re
import subprocess

ROOT = pathlib.Path(__file__).resolve().parents[1]
VERSION_FILE = ROOT / "VERSION"
PACKAGE_VERSION = ROOT / "src" / "seeitfail" / "_version.py"

# YEAR.MONTH, the month from 1 to 12 with no leading zero, as versions require.
_BASE = re.compile(r"\d{4}\.(?:[1-9]|1[0-2])")

_PACKAGE_VERSION_TEXT = '''"""The package version.

The release workflow writes the real version here before it builds; a
checkout of the source reports this development marker instead.
"""

__version__ = "{version}"
'''


def base(text: str, today: datetime.date) -> str:
    """YEAR.MONTH from the VERSION file's [text], or from [today] when it says auto."""
    text = text.strip()
    if text == "auto":
        return f"{today.year}.{today.month}"
    if not _BASE.fullmatch(text):
        raise SystemExit(
            f"VERSION must say auto, or a YEAR.MONTH such as 2026.12 "
            f"(no leading zero in the month); it says {text!r}"
        )
    return text


def next_version(year_month: str, tags: list[str]) -> str:
    """The next version for [year_month], given the git [tags] that already exist."""
    pattern = re.compile(rf"v{re.escape(year_month)}\.\d+")
    return f"{year_month}.{sum(1 for tag in tags if pattern.fullmatch(tag))}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--write", action="store_true", help="write the version into src/seeitfail/_version.py"
    )
    parser.add_argument(
        "--github-output",
        action="store_true",
        help="append version=<version> to the file named by GITHUB_OUTPUT",
    )
    args = parser.parse_args(argv)

    tags = subprocess.run(
        ["git", "tag", "--list", "v*"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split()
    today = datetime.datetime.now(datetime.UTC).date()
    version = next_version(base(VERSION_FILE.read_text(encoding="utf-8"), today), tags)

    if args.write:
        PACKAGE_VERSION.write_text(_PACKAGE_VERSION_TEXT.format(version=version), encoding="utf-8")
    if args.github_output:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
            output.write(f"version={version}\n")
    print(version)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
