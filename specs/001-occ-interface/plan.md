# Plan: occ interface, TDD cycles

Each cycle covers one rule or one component. A cycle is: write a failing
test (red), write the minimum code to pass it (green), refactor, then update
`tasks.md`. Each cycle is validated before the next one starts.

References for the red / green / refactor strategy:
- Martin Fowler, "Test Driven Development": https://martinfowler.com/bliki/TestDrivenDevelopment.html
- Kent Beck, *Test-Driven Development: By Example* (Addison-Wesley, 2002)

## Order

1. **`parse_occ_list()`** first: pure function, no dependency, tested with the
   real `occ list` fixtures (core, non-installed server). The `app:list` fixtures
   are not inputs of this step.
2. **`build_occ_args()`** next: one rule per test, simple cases first (unknown
   command, missing required argument), then options (flag, value, repeatable),
   then variadic arguments and type checks.
3. **`run()`** next: a single test with `run_occ` mocked, checking the chain.
4. **Generated methods** last: names (`occ_` prefix, `:` and `-` replaced),
   signature built from the command table, collision guard at init. Argument
   ordering is out of scope until its rule is specified.

## Testing

- Fixtures live in `tests/unit/module_utils/fixtures/occ/`.
- Validation cases (`validation_cases.json`) are replayed by
  `tests/unit/module_utils/test_occ_validation.py`: one generated test method per
  case, run against `build_occ_args()` with `run_occ` mocked.
- Tests use `unittest` and mocks, see `.specify/memory/constitution.md`.
- Composition with installed apps (core + app fragment) is deferred to v2/v3.
- Definition of done: every task in `tasks.md` is checked, and `ansible-test units`
  and `ansible-test sanity` pass.
