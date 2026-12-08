# Python interface for occ commands

Status: draft, under discussion. Not implemented.

Format: PEP 1 sections. Companion files: `research.md`, `data-model.md`,
`plan.md`, `tasks.md`. Project-wide rules: `.specify/memory/constitution.md`.

## Abstract

Provide a Python interface to call `occ` commands, including commands
exposed by installed apps, without hard-coding their syntax in each module.
The interface is discovered at runtime from the Symfony command definitions
returned by `occ list --format=json`.

Out of scope: the business logic of each app. Modules for a given app keep
writing their own semantic wrappers on top of the generic interface.

Commands in the `config:*` and `app_api:*` namespaces, and `*:worker` commands,
are out of scope for v1 (see Scope of the command table).

## Motivation

- Modules run remotely on the Nextcloud host. Only the Python standard
  library and `ansible.module_utils` are guaranteed to be available.
- `occ` commands depend on the Nextcloud version and on the installed apps.
- `maintenance:install` only exists while the server is not installed.
- Each Ansible task runs its own module process, so a `NCServer` instance
  never outlives a task. There is no cache invalidation across tasks.

## Rationale

1. The command table is loaded once, in `NCServer.__init__`, with
   `occ list --format=json`.
2. Loading must tolerate failure: when the server is not installed, the
   table is partial, and the module continues. An operation on a missing
   command raises an explicit error.
3. No method refreshes the command table. `server_install` does not run further
   commands after installation.
4. (For v2/v3, when apps are integrated.) Apps declare their command namespace
   explicitly. The namespace is never derived from the app id. It is checked
   against the table at init.
5. PHP is used only if an ambiguity cannot be resolved from `occ list`
   (for example, the owner of a command). This is not needed for the first
   iteration.
6. `NCServer.run(command, *args, **kwargs)` is the core entry point. Generated
   methods are a thin layer on top of it and call `run()`.
7. `build_occ_args()` reports rejected calls with a dedicated `OccSpecError`,
   defined in `exceptions.py` and subclassing `OccExceptions`. A module
   catches one exception type for all rejections of its own calls.
8. Signature checks (arity, names, missing required arguments) use
   `inspect.Signature.bind()` from the standard library. Type checks follow
   rules 3 to 10 and are written in-house.

## Specification

### Scope of the command table

The command table is the set of commands parsed from `occ list --format=json`.
It keeps hidden commands and the `_global` namespace. Hidden commands are then
refused by rule 1 of `build_occ_args()`.

Excluded before the table is built:
- `config:*` and `app_api:*`: to be specified later;
- `*:worker`: they never terminate.

An excluded command is unknown to `run()`, and gets no generated method.
On the core fixture, the table holds 262 commands.

### Components

- `plugins/module_utils/occ_spec.py`: spec dataclasses (`OptionSpec`,
  `ArgumentSpec`, `CommandSpec`) and `parse_occ_list()`, which turns the raw
  JSON into a mapping of `CommandSpec`. No dependency on Ansible.
  Model details: `data-model.md`.
- `plugins/module_utils/exceptions.py`: `OccSpecError`, subclassing `OccExceptions`.
- `plugins/module_utils/server.py`: `NCServer.build_occ_args()` builds the
  argument list, and `NCServer.run()` executes it through `run_occ`.
- A method factory in `occ_spec.py` (or a sibling module) builds one method per
  command from the command table. `NCServer.__init__` attaches the generated
  methods to the instance, not to the class.

### Generated methods

- Each method is named `occ_` followed by the command name, with `:` and `-`
  replaced by `_` (`user:add` becomes `occ_user_add`).
- If the generated name already exists on the instance, raise an error at
  init. Do not overwrite silently.
- Each generated method calls `run()`. It contains no argument logic of its own.

### `build_occ_args()` rules

1. The command must exist in the table and must not be hidden, otherwise raise `OccSpecError` (always).
2. Every required argument must be provided, otherwise raise `OccSpecError` (always).
3. A variadic argument (`is_array: true`) is always the last positional argument.
   It accepts zero or more `str` values. If it is required, at least one value
   is needed. Any other extra positional argument follows `on_invalid`.
4. Unknown options follow `on_invalid`.
5. A flag (`accept_value` false) is emitted when `True`, omitted when `False`
   or `None`. Any other value follows `on_invalid`.
6. An option requiring a value and given none follows `on_invalid`.
7. A repeatable option takes a list. A scalar value is wrapped in a list.
8. `None` values are never emitted.
9. When `on_invalid` is `warning` (not implemented in v1), warnings are reported through `module.warn()`.
10. Value types, inferred from the JSON `default` when it is informative:
    - a value option accepts `str` or `int`;
    - if its default is a `bool`, it also accepts `bool`, emitted as `true` or
      `false`;
    - if its default is a `list`, it accepts a list (repeatable option).
    A non-repeatable option never accepts a list. A flag accepts only `bool`. A
    positional argument accepts only `str`. Any other type follows `on_invalid`.
    Option types that the JSON does not expose (for example `app:list:shipped`,
    whose values are only documented in the description) are not inferred. They
    stay `str` or `int` until the override table is specified.
11. Conditional requirements: occ may refuse, at execution time, a call that the
    JSON definition allows, when the requirement depends on an option or on the
    command's own logic (see Known behaviours of occ). The interface does not
    model these in v1. The occ error is raised as `OccExceptions` by `run_occ`.

`on_invalid` is a per-call argument chosen by the module developer. Default:
`error`. Only `error` is implemented for now. `warning` and `ignore` are
reserved for later, once real cases of options missing across versions have
been observed. Any other value raises an explicit error.

### Known behaviours of occ

- Conditional requirements: an argument marked optional in the JSON can be
  required by the command's own logic. Examples: `--all` on
  `circles:memberships`, the `file_id` check in `files:lock`, and
  `user:auth-tokens:delete` (`<id>` or `--last-used-before`). See rule 11.
- `help` accepts invalid options (unknown option, missing value, flag with a
  value) and returns 0. It is a `_global` command, so it is not part of the
  validation cases.

### Validation fixtures

Validation cases are generated, not written by hand. The script
`tests/unit/module_utils/fixtures/occ/tools/generate_validation_cases.py`
builds invocations from the command table and submits them to the real occ
parser. Each case is recorded as `parser_accepted`, `parser_rejected` or
`conditional`, from occ's own parser messages, never from our expectations.
`parser_accepted` means the arguments were valid. It does not mean the command
succeeded: a command can still exit with an error after parsing (see `rc`).

- A refusal is classified as `conditional` when occ reports a missing argument
  (`Not enough arguments`) on a command that declares optional positional
  arguments and whose call was otherwise expected to be accepted. All other
  refusals are `parser_rejected`.
- Each case stores its `argv`, its `outcome`, its exit code (`rc`) and whether
  it was executed. The exit code does not tell a parser refusal from a command
  failure, so the test uses `outcome` only.
- Run it on the Nextcloud host, as the owner of `occ` (usually `www-data`).
  Only PHP and the Nextcloud path are required.
- Commands that change the server are not executed unless `--execute-mutating`
  is given. Their accepted cases are recorded as `not_run`.
- Cases are deduplicated by shape. `unknown_option` is generated for a few
  commands only (`UNKNOWN_OPTION_SAMPLE`), since the refusal is generic parser
  behaviour. `flag_with_value` and `value_required_missing` are generated once per
  option shape (name, value mode, repeatability, default type).
- The fixture is replayed by `tests/unit/module_utils/test_occ_validation.py`.
- The output is reviewed by a human before it is committed. Agents do not commit it.
- The cases must be reproducible from an occ instance. To check it, reset the
  instance, install it again, run the script, and compare the result with the
  committed fixture: same cases (`command`, `kind`, `argv`) and same `outcome`.
  The fixture records the occ version in `status`, so a difference can be traced
  to a version change.
- The script must not depend on state left by a previous run. A run that is not
  reproducible from a reset instance is not a valid source for the fixture.

## Security Implications

- Secrets are passed through `environ_update` or `--password-from-env`, never
  in the argument list, so they do not appear in process listings or logs.
- Commands run through `run_occ`, which switches to the UID owning the `occ`
  file. `run_php_inline` does not perform this switch, so it is not used for
  command execution.

## Rejected Ideas

- Refreshing the command table after app or install operations: not needed,
  since each task is a new process (see Rationale).
- Exploring the Symfony application with PHP by default: `occ list` already
  contains the definitions. PHP is kept as a fallback for ambiguities only.
- Third-party packages (e.g. `jsonschema` at runtime, copied gists): not
  available on every Nextcloud host, and licensing is unclear for gists.
- Per-command override hooks (subclass or callback changing argument mapping):
  not in v1. The fallback is `run()`.
- `ansible.module_utils.common.arg_spec.ArgumentSpecValidator` for validation:
  it validates module parameters and coerces their values, which does not match
  occ calls, where values must be passed exactly as given. Signature checks use
  `inspect.Signature.bind()` instead (rule 8 in Rationale).

## Open Issues

These are intentionally left open. They will be settled when real cases
show which answer is needed.

- Handling of version-specific option aliases: a static table in
  `occ_spec.py`, or a resolution step at init.
- Whether `parse_occ_list()` keeps the descriptions for debugging.
- Type override table for options whose type the JSON does not expose
  (e.g. `app:list:shipped`). Planned for v2.
- Composition with installed apps (core plus the `groupfolders` fragment), needed
  for commands injected by external apps. Planned for v2/v3.
