# Tasks: occ interface

Status legend: `[ ]` not started, `[x]` done. Tasks are validated one by one.

## Fixtures

- [x] Save `occ_list_core.json` (installed server, no app)
- [x] Save `occ_list_not_installed.json`
- [x] Save `occ_list_app_groupfolders.json` (app fragment, kept for the deferred composition, v2/v3)
- [x] Save `app_list_shipped.json` and `app_list_external_empty.json`
- [x] Generate the validation cases with `tools/generate_validation_cases.py` (reset, install, run as `www-data`)
- [ ] Human review of `validation_cases.json` before commit

## Cycle 1: `parse_occ_list()`

- [ ] Test: core fixture yields the expected number of commands
- [ ] Test: `arguments: []` is normalized to an empty tuple
- [ ] Test: option keys are without dashes, `name` keeps the CLI name
- [ ] Test: `shortcut` `""` becomes `None`
- [ ] Test: value mode is derived from `accept_value` and `is_value_required`
- [ ] Test: non-installed fixture parses without error
- [ ] Test: core fixture keeps 262 commands, with no `config:*`, `app_api:*` or `*:worker` entry
- [ ] Implement `ValueMode` (`StrEnum`) and dataclasses in `occ_spec.py`
- [ ] Implement `parse_occ_list()`

## Cycle 2: `build_occ_args()`

- [ ] Add `OccSpecError` to `exceptions.py`, subclassing `OccExceptions`
- [ ] Test: validation fixture replays through `build_occ_args()` (`test_occ_validation.py`)
- [ ] Test: hidden command is refused with `OccSpecError`
- [ ] Test: unknown command raises
- [ ] Test: unknown option follows `on_invalid` (raises with the default `error`)
- [ ] Test: extra positional argument, on a command without variadic, follows `on_invalid`
- [ ] Test: missing required argument raises
- [ ] Test: flag `True` is emitted, `False` and `None` are omitted
- [ ] Test: repeatable option takes a list, scalar is wrapped
- [ ] Test: `None` values are never emitted
- [ ] Test: unsupported `on_invalid` value raises
- [ ] Test: variadic argument with zero values is accepted when not required
- [ ] Test: variadic argument with several values emits each value in order
- [ ] Test: required variadic argument with no value raises `OccSpecError`
- [ ] Test: non-`str` value for a positional argument raises
- [ ] Test: `bool` for a value option raises when its default is not a `bool`
- [ ] Test: `bool` for a value option with a `bool` default is emitted as `true` or `false`
- [ ] Test: `str` for a value option with a `None` default is emitted as `--opt=value`
- [ ] Test: list for a non-repeatable option raises
- [ ] Test: non-`bool` for a flag raises
- [ ] Implement `build_occ_args()`

## Cycle 3: `run()`

- [ ] Test: `run()` builds the arguments and calls `run_occ` (mocked)
- [ ] Implement `run()`

## Cycle 4: generated methods

- [ ] Test: command `user:add` produces method `occ_user_add`
- [ ] Test: `:` and `-` are replaced by `_` in generated names
- [ ] Test: generated signature matches the command table (required positional, keyword-only options)
- [ ] Test: a name already present on the instance raises at init
- [ ] Test: variadic argument becomes `VAR_POSITIONAL` in the generated signature
- [ ] Test: generated method calls `run()` with the same arguments
- [ ] Implement the factory and the attachment in `NCServer.__init__`

## Deferred to v2/v3

- Composition with installed apps (core + `occ_list_app_groupfolders.json`), needed for commands injected by external apps.
