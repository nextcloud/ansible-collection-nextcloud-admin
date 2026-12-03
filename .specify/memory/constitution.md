# Constitution

Project principles that apply to every feature in this repository.

## Code

- Use only the Python standard library, targeting Python 3.12 or later.
  Do not reinvent a concept the standard library already provides.
- `ansible.module_utils` is allowed, as it ships with the module payload.
  No third-party package.
- Annotate every parameter and return value.
- Every method and function has a docstring.
- Format with black.
- Follow PEP 8 naming: `snake_case` for functions, methods and variables,
  `PascalCase` for classes, `UPPER_CASE` for constants.
- Write code, comments and docstrings in English.

## Execution of occ

- Never build a shell command string. Pass the argument list to `run_occ`.
- Secrets never appear in the argument list. Use `environ_update` or
  `--password-from-env`.
- Run occ only through `run_occ`, never through `run_php_inline`.
- Do not add options that `run_occ` already adds (`--no-ansi`,
  `--no-interaction`).

## Tests

- Tests use `unittest` and mocks, following `tests/unit/module_utils/test_server.py`.
- Fixtures come from real `occ` output, never from assumptions about it.
- Agents never commit changes to TDD tests or fixtures. Only a human commits them.
