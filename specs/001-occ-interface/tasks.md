# Tasks: occ interface

Status legend: `[ ]` not started, `[x]` done. Tasks are validated one by one.

## Fixtures

- [x] Save `occ_list_core.json` (installed server, no app)
- [x] Save `occ_list_not_installed.json`
- [x] Save `occ_list_app_groupfolders.json` (app fragment)
- [x] Save `app_list_shipped.json` and `app_list_external_empty.json`

## Cycle 1: `parse_occ_list()`

- [ ] Test: core fixture yields the expected number of commands
- [ ] Test: `arguments: []` is normalized to an empty tuple
- [ ] Test: option keys are without dashes, `name` keeps the CLI name
- [ ] Test: `shortcut` `""` becomes `None`
- [ ] Test: value mode is derived from `accept_value` and `is_value_required`
- [ ] Test: non-installed fixture parses without error
- [ ] Implement dataclasses in `occ_spec.py`
- [ ] Implement `parse_occ_list()`

## Cycle 2: `build_occ_args()`

- [ ] Test: unknown command raises
- [ ] Test: missing required argument raises
- [ ] Test: flag `True` is emitted, `False` and `None` are omitted
- [ ] Test: repeatable option takes a list, scalar is wrapped
- [ ] Test: `None` values are never emitted
- [ ] Test: unsupported `on_invalid` value raises
- [ ] Implement `build_occ_args()`

## Cycle 3: `run()`

- [ ] Test: `run()` builds the arguments and calls `run_occ` (mocked)
- [ ] Implement `run()`

## Composition

- [ ] Test: core fixture + app fragment equals the full enabled capture
