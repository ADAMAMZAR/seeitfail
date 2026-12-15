"""Running mutations: a clean run first, then each mutation in turn, then the restored code."""

from __future__ import annotations

import pathlib
import time
from collections.abc import Callable
from dataclasses import dataclass

from seeitfail import edit, process, runners
from seeitfail.spec import Mutation, Spec

CAUGHT = "CAUGHT"
MISSED = "MISSED"
WRONG_REASON = "WRONG REASON"
SKIP = "SKIP"
UNRESTORED = "UNRESTORED"

# A mutated run may take this many times as long as the clean run of the same
# command, and at least this many seconds, before it counts as a hang.
HANG_FACTOR = 5
HANG_FLOOR = 300.0


@dataclass(frozen=True)
class Verdict:
    """What one mutation came to."""

    kind: str
    name: str
    detail: str = ""

    def __str__(self) -> str:
        return f"{self.kind} {self.name}" + (f": {self.detail}" if self.detail else "")


def hang_limit(clean_seconds: float | None) -> float | None:
    """How long a mutated run may take, from how long its clean run took."""
    if clean_seconds is None:
        return None
    return max(HANG_FLOOR, HANG_FACTOR * clean_seconds)


def run_one(mutation: Mutation, root: pathlib.Path, *, timeout: float | None = None) -> Verdict:
    """Apply [mutation], run its command, put the file back, and judge the run.

    [timeout] bounds the run unless the mutation sets its own.
    """
    path = root / mutation.file
    if not path.is_file():
        return Verdict(SKIP, mutation.name, f"file not found: {mutation.file}")
    original = path.read_bytes()
    changed, why = edit.mutated(original, mutation.old, mutation.new, mutation.file)
    if changed is None:
        return Verdict(SKIP, mutation.name, why)
    started = time.time()
    with edit.applied(path, original, changed):
        outcome = process.run(
            mutation.cmd, root / mutation.cwd, timeout=mutation.timeout or timeout
        )
    return judge(mutation, root, outcome, started)


def judge(
    mutation: Mutation, root: pathlib.Path, outcome: process.Outcome, started: float
) -> Verdict:
    """The verdict on a mutated run that began at [started] and ended as [outcome]."""
    name = mutation.name
    if outcome.code is None:
        return Verdict(SKIP, name, outcome.problem)
    runner = runners.kind(mutation.cmd)
    compile_error = runners.compile_error(runner, outcome.output)
    reports = mutation.junit or runners.DEFAULT_REPORTS.get(runner)
    if reports:
        failures = runners.junit_failures(reports, root / mutation.cwd, started)
        if outcome.code != 0 and not compile_error:
            if failures is None:
                return Verdict(
                    SKIP, name, "no JUnit report was written: the run failed before its tests"
                )
            if not failures:
                return Verdict(
                    SKIP, name, "the run failed, but its JUnit reports show no failing test"
                )
        failures = failures or []
    else:
        failures = runners.failing_tests(runner, outcome.output)
    if outcome.code == 0:
        return Verdict(MISSED, name)
    missing = runners.missing_expectations(mutation.expect, outcome.output)
    if missing:
        shown = ", ".join(f'"{text}"' for text in missing)
        return Verdict(WRONG_REASON, name, f"the run failed, but its output does not show {shown}")
    if compile_error and not failures:
        return Verdict(CAUGHT, name, "by a compile error, not by a failing test")
    return Verdict(CAUGHT, name, " | ".join(sorted({line[:90] for line in failures})))


def run_spec(
    spec: Spec, *, baseline: bool = True, report: Callable[[str], None] | None = None
) -> list[Verdict]:
    """Run every mutation in [spec] and return the verdicts.

    Each distinct command first runs once with nothing changed, and must
    pass: a command that already fails would make every mutation of it look
    caught.  Afterwards each command that ran a mutation, unless it is a
    runner that keeps nothing it built (``runners.restore_run_needed``), runs
    once more on the restored code, which rebuilds anything it builds and
    proves the restore; a failure there is reported UNRESTORED.  [report]
    receives each line of progress as it happens.
    """
    say = report or (lambda line: None)
    clean: dict[tuple[str, str | tuple[str, ...]], str] = {}
    took: dict[tuple[str, str | tuple[str, ...]], float] = {}
    ran: dict[tuple[str, str | tuple[str, ...]], Mutation] = {}
    verdicts: list[Verdict] = []
    for mutation in spec.mutations:
        key = (mutation.cwd, mutation.cmd)
        if baseline and key not in clean:
            outcome = process.run(mutation.cmd, spec.root / mutation.cwd, timeout=mutation.timeout)
            took[key] = outcome.seconds
            clean[key] = "" if outcome.code == 0 else outcome.summary
        if baseline and clean[key]:
            verdict = Verdict(
                SKIP, mutation.name, f"the command fails even without the mutation: {clean[key]}"
            )
        else:
            verdict = run_one(mutation, spec.root, timeout=hang_limit(took.get(key)))
            if verdict.kind != SKIP:
                ran[key] = mutation
        verdicts.append(verdict)
        say(str(verdict))
    for mutation in ran.values():
        if not runners.restore_run_needed(mutation.cmd):
            continue
        command = _shorten(mutation.command_text)
        outcome = process.run(mutation.cmd, spec.root / mutation.cwd, timeout=mutation.timeout)
        if outcome.code == 0:
            say(f"restored: `{command}` passes again")
            continue
        verdict = Verdict(
            UNRESTORED, f"`{command}`", f"fails on the restored code: {outcome.summary}"
        )
        verdicts.append(verdict)
        say(str(verdict))
    return verdicts


def _shorten(text: str, limit: int = 80) -> str:
    return text if len(text) <= limit else text[: limit - 3] + "..."
