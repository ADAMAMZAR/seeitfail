"""The ``seeitfail`` command.

Exit status: 0 when every mutation was caught (or, for ``check``, is up to
date), 1 when any was not, 2 when seeitfail could not do its job (a spec it
cannot use, or a file it could not put back), and 130 when interrupted.
"""

from __future__ import annotations

import argparse
import dataclasses
import pathlib
import sys
from collections.abc import Sequence

from seeitfail import __version__, check, colour, find, process, run, spec
from seeitfail.edit import RestoreError
from seeitfail.spec import Spec, SpecError


class UsageError(Exception):
    """The command line asks for something that cannot be done."""


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line [argv] (by default, this process's) and return the exit status."""
    # Test output is echoed back as it is.  On a console that cannot show one
    # of its characters, printing it would otherwise end the run before the
    # summary is reported.
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(errors="backslashreplace")
    args = _parser().parse_args(argv)
    try:
        return args.handler(args)
    except (SpecError, UsageError, RestoreError) as exc:
        _error(str(exc))
        return 2
    except KeyboardInterrupt:
        _error("interrupted; every file it changed has been put back")
        return 130


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="seeitfail",
        description="Check that your tests fail when the code breaks.",
    )
    parser.add_argument("--version", action="version", version=f"seeitfail {__version__}")

    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument(
        "--root",
        type=pathlib.Path,
        help="the folder the paths in specs start from (default: the top of the git repository)",
    )
    specs = argparse.ArgumentParser(add_help=False)
    specs.add_argument(
        "specs",
        nargs="*",
        metavar="SPEC",
        help="spec files, folders or patterns (default: the seeitfail folder)",
    )

    commands = parser.add_subparsers(title="commands", metavar="COMMAND", required=True)

    run_command = commands.add_parser(
        "run",
        parents=[specs, shared],
        help="break the code as each spec says, run the tests, and put the code back",
        description=(
            "Break the code as each spec says, one mutation at a time, run the command "
            "that should notice, and put the code back."
        ),
    )
    run_command.add_argument(
        "--only",
        action="append",
        default=[],
        metavar="TEXT",
        help="run only the mutations whose name contains TEXT (may be given more than once)",
    )
    run_command.add_argument(
        "--no-baseline",
        action="store_true",
        help="skip the first run of each command with nothing changed "
        "(only when you have just seen it pass)",
    )
    run_command.add_argument(
        "--low-priority",
        action="store_true",
        help="run at low priority, so the computer stays responsive",
    )
    run_command.set_defaults(handler=_run)

    check_command = commands.add_parser(
        "check",
        parents=[specs, shared],
        help="check that every mutation is up to date with the code; runs nothing",
        description=(
            "Check that every mutation is up to date with the code: its old text is in its "
            "file exactly once, and the tests it expects to fail still exist.  Runs nothing."
        ),
    )
    check_command.add_argument(
        "--verbose", action="store_true", help="list every mutation, not only the stale ones"
    )
    check_command.set_defaults(handler=_check)

    list_command = commands.add_parser(
        "list", parents=[specs, shared], help="list the mutations in the specs"
    )
    list_command.set_defaults(handler=_list)

    find_command = commands.add_parser(
        "find",
        parents=[shared],
        help="find the mutations that depend on a file, or that run a test file",
        description=(
            "Find the mutations whose old text is in a file, with the line it is on now, "
            "or the mutations whose command runs a test file."
        ),
    )
    find_command.add_argument(
        "file", nargs="?", type=pathlib.Path, help="a file: the mutations anchored in it"
    )
    find_command.add_argument(
        "--lines", metavar="FIRST-LAST", help="only the mutations anchored within these lines"
    )
    find_command.add_argument(
        "--runs",
        type=pathlib.Path,
        metavar="TEST_FILE",
        help="a test file: the mutations whose command runs it",
    )
    find_command.add_argument(
        "--spec",
        action="append",
        default=[],
        dest="specs",
        metavar="SPEC",
        help="the specs to search (default: the seeitfail folder; may be given more than once)",
    )
    find_command.set_defaults(handler=_find)
    return parser


def _run(args: argparse.Namespace) -> int:
    specs = _load(args)
    if args.only:
        specs = [
            dataclasses.replace(one, mutations=chosen)
            for one in specs
            if (chosen := tuple(m for m in one.mutations if any(t in m.name for t in args.only)))
        ]
        if not specs:
            wanted = " or ".join(f'"{text}"' for text in args.only)
            raise UsageError(f"no mutation's name contains {wanted}")
    if args.low_priority:
        process.lower_priority()

    paint = colour.for_stream(sys.stdout)
    several = len(specs) > 1
    results: list[tuple[Spec, list[run.Verdict]]] = []
    with process.interrupted_by_sigterm():
        for one in specs:
            indent = ""
            if several:
                print(("\n" if results else "") + _shown(one.path), flush=True)
                indent = "  "
            verdicts = run.run_spec(
                one,
                baseline=not args.no_baseline,
                report=lambda line, indent=indent: print(indent + paint.line(line), flush=True),
            )
            results.append((one, verdicts))

    print()
    if several:
        width = max(len(_shown(one.path)) for one, _ in results)
        for one, verdicts in results:
            shown = paint.count(_caught(verdicts), _all_caught(verdicts))
            print(f"{_shown(one.path).ljust(width)}  {shown}")
            for verdict in verdicts:
                if verdict.kind != run.CAUGHT:
                    print(f"    {paint.line(str(verdict))}")
        print()
    every = [verdict for _, verdicts in results for verdict in verdicts]
    print(paint.count(_caught(every), _all_caught(every)))
    return 0 if all(verdict.kind == run.CAUGHT for verdict in every) else 1


def _check(args: argparse.Namespace) -> int:
    specs = _load(args)
    paint = colour.for_stream(sys.stdout)
    several = len(specs) > 1
    total = stale = 0
    for one in specs:
        # Once per spec: finding the path to show costs two lookups on disk.
        prefix = f"{_shown(one.path)}: " if several else ""
        for mutation in one.mutations:
            total += 1
            label = prefix + mutation.name
            problems = check.problems(mutation, one.root)
            if problems:
                stale += 1
                print(paint.line(f"STALE {label}: {'; '.join(problems)}"))
            elif args.verbose:
                print(f"ok {label}")
    if stale or args.verbose:
        print()
    print(paint.count(f"{total - stale} of {_count(total, 'mutation')} up to date", not stale))
    return 1 if stale else 0


def _list(args: argparse.Namespace) -> int:
    specs = _load(args)
    for one in specs:
        if len(specs) > 1:
            print(_shown(one.path))
        for mutation in one.mutations:
            print(("  " if len(specs) > 1 else "") + mutation.name)
    return 0


def _find(args: argparse.Namespace) -> int:
    if (args.file is None) == (args.runs is None):
        raise UsageError("give a FILE, or --runs TEST_FILE, but not both")
    if args.runs is not None and args.lines:
        raise UsageError("--lines goes with a FILE, not with --runs")
    specs = _load(args)
    if args.runs is not None:
        found = find.running(specs, args.runs)
        for item in found:
            print(f"{_shown(item.spec)} | {item.name}")
        verb = "runs" if len(found) == 1 else "run"
        print(f"{_count(len(found), 'mutation')} {verb} {_shown(args.runs)}")
        return 0
    found = find.anchored_in(specs, args.file, _lines(args.lines) if args.lines else None)
    for item in found:
        where = f"line {item.line}" if item.line is not None else "no longer applies"
        print(f"{_shown(item.spec)} | {where} | {item.name}")
    print(f"{_count(len(found), 'mutation')} anchored in {_shown(args.file)}")
    return 1 if any(item.line is None for item in found) else 0


def _load(args: argparse.Namespace) -> list[Spec]:
    root = args.root.resolve() if args.root else None
    paths = spec.find(args.specs, root or spec.project_root(pathlib.Path.cwd()))
    return [spec.load(path, root) for path in paths]


def _lines(text: str) -> tuple[int, int]:
    first, _, last = text.partition("-")
    try:
        span = (int(first), int(last or first))
    except ValueError:
        raise UsageError(f"--lines takes FIRST-LAST, such as 40-80, not {text!r}") from None
    if span[0] > span[1]:
        raise UsageError(f"--lines {text}: the first line comes after the last")
    return span


def _caught(verdicts: list[run.Verdict]) -> str:
    counted = [verdict for verdict in verdicts if verdict.kind != run.UNRESTORED]
    caught = sum(verdict.kind == run.CAUGHT for verdict in counted)
    return f"{caught} of {len(counted)} caught"


def _all_caught(verdicts: list[run.Verdict]) -> bool:
    return all(verdict.kind == run.CAUGHT for verdict in verdicts)


def _count(number: int, noun: str) -> str:
    return f"{number} {noun}" + ("" if number == 1 else "s")


def _shown(path: pathlib.Path) -> str:
    """[path] relative to the current folder when it is below it, for output."""
    try:
        return path.resolve().relative_to(pathlib.Path.cwd().resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _error(message: str) -> None:
    print(f"seeitfail: {message}", file=sys.stderr)
