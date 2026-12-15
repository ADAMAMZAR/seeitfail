# Security

## Specs run commands

A spec names commands, and seeitfail runs them, with your permissions. It
also changes files in your working copy while it runs. Treat a spec like a
build script or a Makefile: run only specs you trust. Be careful with specs
from a pull request by someone you do not know, and run seeitfail in CI with
no secrets available to such pull requests.

## Reporting a vulnerability

Please report security problems privately, through **Report a
vulnerability** on this repository's **Security** tab, not in a public issue.
You will get an answer within a week.
