---
name: run-tests
description: Run the Spendly pytest suite inside the project venv, then report a clear pass/fail summary. Use when the user asks to run tests, check the test suite, verify tests pass, or after making code changes that should be verified.
allowed-tools: Bash(source *), Bash(python3 *), Bash(pytest*), Bash(./venv/*), Bash(ls*), Read
---

# Run tests + report

Run the Spendly test suite and give the user a concise, actionable report.

## Steps

1. **Use the project venv.** Tests depend on Flask/pytest installed there.
   Run pytest through the venv so the right interpreter is used:

   ```bash
   source venv/bin/activate && pytest -q
   ```

   If `venv/` does not exist, tell the user to create it and install deps
   (`python3 -m venv venv && source venv/bin/activate && pip install -r requirements.txt`)
   rather than installing anything yourself.

2. **Capture the full output** — pass counts, failures, and any errors.
   For a deeper look at failures, re-run just the failing tests verbosely:

   ```bash
   source venv/bin/activate && pytest path/to/test_file.py::test_name -vv
   ```

3. **Report** in this shape:
   - One-line verdict: `✅ N passed` or `❌ M failed / N passed`.
   - For each failure: the test name, the assertion or exception, and the
     `file:line` where it originated.
   - A short, specific hypothesis for the likely cause when it's clear from
     the traceback. Do not guess wildly — say "cause unclear" if it is.

## Rules

- **Do not edit code or tests to make them pass** unless the user explicitly
  asks you to fix them. Reporting is the default job of this skill.
- Never touch or delete `spendly.db`. Tests already run against a temporary
  database via the `clean_db` fixture — if a test seems to hit the real DB,
  flag it as a bug rather than working around it.
- Keep the report tight. Show raw pytest output only for the failing tests,
  not the whole run.
