# Changelog

Versions are YEAR.MONTH.PATCH: see [Releasing](docs/05_infrastructure/runbooks/01_releasing.md).

## Unreleased

## 2026.12.0 (2026-12-15)

The first release.

- `seeitfail run` breaks the code as each spec says, one mutation at a time,
  runs the command that should notice, and puts the code back.
- `seeitfail check` finds mutations that no longer match the code, without
  running anything.
- `seeitfail list` lists mutations, and `seeitfail find` lists the mutations
  that depend on a file or run a test file.
- Specs in plain text, with code written exactly as it is, or in JSON.
- Colour codes in a command's output are removed before the expected text
  is looked for, so a coloured report matches the same spec.
- Knows how pytest, flutter test, dart test, go test, node --test and Gradle
  report a failing test, and reads any JUnit XML report.
- A GitHub Action and a pre-commit hook.
