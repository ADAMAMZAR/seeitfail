# Verdicts

`seeitfail run` prints one line for each mutation, then a count:

```console
CAUGHT a refund needs approval: FAILED tests/test_refunds.py::test_refund_needs_approval - Failed: DID NOT RA...
MISSED a refund cannot exceed the payment
restored: `pytest tests/test_refunds.py` passes again

1 of 2 caught
```

It exits with status 0 only when every mutation was caught.

In a terminal, each verdict comes in its colour: CAUGHT green, MISSED and
UNRESTORED red, WRONG REASON and SKIP yellow, and the count green when
everything was caught. Output sent to a file or another program stays plain.
`NO_COLOR` keeps it plain everywhere, and `FORCE_COLOR` colours it anywhere.

## CAUGHT

The command failed, and its output shows every `expect` text. The test noticed
the break.

After the colon, seeitfail lists the failing tests it found in the output, so
you can see which test caught it. If the only failure was a compile error, it
says so: write an `expect` to turn that into WRONG REASON.

## MISSED

The command passed with the code broken. Either the test does not reach this
code, or its assertions do not check what the change broke. Either way, the
guard is not tested.

What to do: strengthen the test, or write a test that covers the guard. If the
guard turns out not to matter, consider removing it.

## WRONG REASON

The command failed, but its output does not show the `expect` texts. Something
other than the expected test failed. Most often, the change stopped the code
compiling.

What to do: change the mutation so the code still compiles, or correct the
`expect` text if the test was renamed. `seeitfail check` finds renamed tests
for most runners.

## SKIP

Nothing was proved, for the reason given:

| Reason | What to do |
|---|---|
| The old text is not in the file, or appears more than once | The code has changed. Update the old text, using `seeitfail check` and `seeitfail find`. |
| File not found | The file was moved or renamed. Update `file`. |
| The command did not start | The program is not installed, or not on PATH. |
| The command fails even without the mutation | Fix the failing tests first. |
| Still running after the time limit | The change made the test hang. A hang is not a failure: make the test fail fast instead, for example with a timeout inside the test. |
| No JUnit report was written | The command failed before running any test, for example while building. |

A SKIP counts against the run: the exit status is 1.

## UNRESTORED

After all the mutations, seeitfail runs each command once more, on the
restored code. UNRESTORED means that run failed: something the command builds
or caches still holds a mutated version, or the command fails for another
reason. Look at the output after the restore, and clean the build if you need
to.

## Exit status

| Status | Meaning |
|---|---|
| 0 | Every mutation was caught (`run`), or is up to date (`check`). |
| 1 | At least one was not. |
| 2 | seeitfail could not do its job: a spec it cannot use, a bad command line, or a file it could not put back. |
| 130 | The run was stopped. Every file was put back. |
