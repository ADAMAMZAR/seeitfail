# seeitfail

Check that your tests fail when the code breaks.

Choose the code to break and the test that should catch it. seeitfail makes
that change, runs the test and puts your file back exactly. A test that still
passes with its code broken is not checking that code: it may never reach it,
or its assertion may be too weak to notice. Each change is written down in a
spec file, so you can run it again whenever the code changes.

## Install

```sh
pipx install seeitfail
```

Or `uv tool install seeitfail`, or `pip install seeitfail`. It needs Python
3.11 or newer, and nothing else. Your tests can be in any language.

## Try it

Say `billing/refunds.py` refuses a refund that nobody approved, and a test
checks that it does:

```python
if not approved:
    raise RefundError("needs approval")
```

Write a spec, `seeitfail/refunds.txt`, at the top of your project:

```text
=== a refund needs approval
file: billing/refunds.py
cmd: pytest tests/test_refunds.py
expect: FAILED tests/test_refunds.py::test_refund_needs_approval
--- old
if not approved:
--- new
if False:
--- end
```

Then run it:

```console
$ seeitfail run
CAUGHT a refund needs approval: FAILED tests/test_refunds.py::test_refund_needs_approval
restored: `pytest tests/test_refunds.py` passes again

1 of 1 caught
```

The old text must appear exactly once in the file. Code between the markers
is taken exactly as written, over as many lines as you need. `expect` names
the failure that proves the right test caught the change. Without it, any
failure counts, even a syntax error. Specs can also be written in JSON.

## Verdicts

| Verdict | What it means |
|---|---|
| CAUGHT | The command failed the way `expect` says. The test does its job. |
| MISSED | The command passed with the code broken. The test does not check this. |
| WRONG REASON | The command failed, but not with the expected failure. Often the change stopped the code compiling. |
| SKIP | Nothing was proved: the old text was not found, the command did not start, it failed even without the change, or it hung. |
| UNRESTORED | The command fails after the code was put back, so something it built still holds the change. |

Every file is put back byte for byte, even when you stop a run halfway.

## Commands

```sh
seeitfail run [SPEC...]     # break the code, run the tests, put the code back
seeitfail check [SPEC...]   # check that every spec still matches the code; runs nothing
seeitfail list [SPEC...]    # list the mutations
seeitfail find FILE         # list the mutations that depend on a file
```

Without a SPEC, seeitfail reads every spec (`.txt` or `.json`) in the
`seeitfail` folder at the top of your git repository. `seeitfail check` takes seconds, so it
fits in CI: it fails when a change to the code has left a spec behind.

## Test runners

seeitfail can run any command. For these, it also knows how a failing test is
reported, and `check` makes sure the tests a spec expects still exist:

- pytest
- flutter test and dart test
- go test
- node --test
- Gradle, and anything else that writes JUnit XML reports

## Documentation

The [docs](docs/README.md) cover writing specs, each verdict, each test
runner, running seeitfail in CI, and how it compares with mutation testing
tools. The [examples](examples/README.md) folder has a small working project
for each test runner.

## License

[Apache-2.0](LICENSE). Copies must keep the [NOTICE](NOTICE) file, and the
licence gives no right to the name seeitfail.
