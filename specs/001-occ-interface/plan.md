# Plan: occ interface, TDD cycles

Each cycle covers one rule or one component. A cycle is: write a failing
test (red), write the minimum code to pass it (green), refactor, then update
`tasks.md`. Each cycle is validated before the next one starts.

References for the red / green / refactor strategy:
- Martin Fowler, "Test Driven Development": https://martinfowler.com/bliki/TestDrivenDevelopment.html
- Kent Beck, *Test-Driven Development: By Example* (Addison-Wesley, 2002)

## Order

1. **`parse_occ_list()`** first: pure function, no dependency, tested with the
   real fixtures (core, app enabled through the fragment, non-installed server,
   app list outputs).
2. **`build_occ_args()`** next: one rule per test, simple cases first (unknown
   command, missing required argument), then options (flag, value, repeatable).
3. **`run()`** last: a single test with `run_occ` mocked, checking the chain.

## Testing

- Fixtures live in `tests/unit/module_utils/fixtures/occ/`.
- The composition test (core + app fragment) checks the fragment against a
  full capture kept outside the repository (`occ_list_after_install.json`).
- Tests use `unittest` and mocks, see `.specify/memory/constitution.md`.
