# Compared with mutation testing

Mutation testing tools, such as mutmut for Python, Stryker for JavaScript, PIT
for Java and cargo-mutants for Rust, make hundreds of small changes to your
code automatically, and score your test suite by how many of them it catches.
seeitfail does a different, narrower job. The two work well together.

## What each is for

| You want to | Use |
|---|---|
| Find weak tests you did not know about | A mutation testing tool. seeitfail only checks the changes you write down. |
| Get one score for the whole test suite | A mutation testing tool. seeitfail gives one verdict per mutation. |
| Prove that a specific guard is tested, and keep that proof | seeitfail. A generated change may not be the one you care about, and has no lasting name. |
| Know that the right test caught it | seeitfail. It names the test that must fail, and a different failure reads WRONG REASON. |
| Guard config files, scripts, or a project in several languages | seeitfail. One spec format covers any file and any command. |
| Check slow test suites, such as Flutter or Android | seeitfail. A few chosen changes finish where hundreds would not. |
| Check that a new test fails when its fix is undone | seeitfail. The undo becomes a mutation, kept and run again. |

## What seeitfail costs

- **You write each mutation.** Generated tools need no writing.
- **Mutations follow the code.** A mutation matches exact text, so changing
  that text makes it stale. `seeitfail check` finds stale mutations in
  seconds, and `seeitfail find` lists the ones a change will affect.
- **Each mutation runs its whole command.** Mature mutation testing tools run
  only the tests that touch a change, and skip changes that would not compile.

## Using both

Run a mutation testing tool now and then, to find tests that need work. When
you fix one, or add a guard you care about, write a seeitfail mutation for it,
so you will know if it stops being tested.
