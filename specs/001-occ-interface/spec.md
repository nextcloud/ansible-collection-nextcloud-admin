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
3. No `refresh_capabilities()`. `server_install` does not run further
   commands after installation.
4. Apps declare their command namespace explicitly. The namespace is never
   derived from the app id. It is checked against the table at init.
5. PHP is used only if an ambiguity cannot be resolved from `occ list`
   (for example, the owner of a command). This is not needed for the first
   iteration.
6. Explicit calls first: `NCServer.run(command, *args, **kwargs)`.

## Specification

### Components

- `plugins/module_utils/occ_spec.py`: spec dataclasses (`OptionSpec`,
  `ArgumentSpec`, `CommandSpec`) and `parse_occ_list()`, which turns the raw
  JSON into a mapping of `CommandSpec`. No dependency on Ansible.
  Model details: `data-model.md`.
- `plugins/module_utils/server.py`: `NCServer.build_occ_args()` builds the
  argument list, and `NCServer.run()` executes it through `run_occ`.

### `build_occ_args()` rules

1. The command must exist in the table, otherwise raise (always).
2. Every required argument must be provided, otherwise raise (always).
3. Extra positional arguments follow `on_invalid`, unless the spec is variadic.
4. Unknown options follow `on_invalid`.
5. A flag (`accept_value` false) is emitted when `True`, omitted when `False`
   or `None`. Any other value follows `on_invalid`.
6. An option requiring a value and given none follows `on_invalid`.
7. A repeatable option takes a list. A scalar value is wrapped in a list.
8. `None` values are never emitted.
9. Warnings are reported through `module.warn()`.

`on_invalid` is a per-call argument chosen by the module developer. Default:
`error`. Only `error` is implemented for now. `warning` and `ignore` are
reserved for later, once real cases of options missing across versions have
been observed. Any other value raises an explicit error.

## Security Implications

- Secrets are passed through `environ_update` or `--password-from-env`, never
  in the argument list, so they do not appear in process listings or logs.
- Commands run through `run_occ`, which switches to the UID owning the `occ`
  file. `run_php_inline` does not perform this switch, so it is not used for
  command execution.

## Rejected Ideas

- Refreshing the capability table after app or install operations: not needed,
  since each task is a new process (see Rationale).
- Exploring the Symfony application with PHP by default: `occ list` already
  contains the definitions. PHP is kept as a fallback for ambiguities only.
- Third-party packages (e.g. `jsonschema` at runtime, copied gists): not
  available on every Nextcloud host, and licensing is unclear for gists.

## Open Issues

These are intentionally left open. They will be settled when real cases
show which answer is needed.

- Handling of version-specific option aliases: a static table in
  `occ_spec.py`, or a resolution step at init.
- Whether `ansible.module_utils.common.arg_spec.ArgumentSpecValidator` is
  used for validation, or validation is written in-house.
- Whether `parse_occ_list()` keeps the descriptions for debugging.
- Whether a decorator generating methods from the spec is worth adding later.
