# Roadmap

Ideas for what comes next, roughly in order. None of them is promised.

- **More test runners.** Jest, Vitest, cargo test, RSpec and Maven came in
  2026.12.2. PHPUnit, dotnet test and swift test are open issues, and so is a
  check, for the new runners, that the tests a spec expects still exist.
- **Mutations for one operating system.** A field that runs a mutation only
  on Windows, Linux or macOS, for guards that exist on one of them.
- **Converting a spec** from JSON to plain text, and back.
- **Restoring after a crash.** A command that finds the copies a killed run
  left in the temp folder and puts them back.
- **Suggested mutations.** Given a change to the code, propose mutations for
  the guards it touches.
