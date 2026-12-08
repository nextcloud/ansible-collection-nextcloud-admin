# Research: observed occ data

Measured on the core fixture (`tests/unit/module_utils/fixtures/occ/occ_list_core.json`):
289 commands, 3156 options, 306 arguments, 50 namespaces (including `_global`).

Commands:
- Keys: `name`, `description`, `usage`, `help`, `hidden`, `definition`.
- `hidden` is always a boolean. 4 commands are hidden.
- `definition.arguments` is `[]` instead of `{}` for 97 commands. Normalize to an empty mapping.

Options:
- Keys: `name`, `shortcut`, `accept_value`, `is_value_required`, `is_multiple`, `description`, `default`.
- The `definition.options` mapping is keyed by the name without dashes (`display-name`).
  The `name` field holds the CLI name (`--display-name`).
- Value modes (`accept_value`, `is_value_required`) and their meaning follow the
  Symfony console semantics: https://symfony.com/doc/current/console/input.html
  Observed counts: flag 2808, optional value 173, required value 175.
- Default types: `null`, `bool`, `str`, `list`, `int`.
- `shortcut` is `""` (no shortcut), a short form such as `-n`, or `-v|-vv|-vvv` for `verbose`.

Arguments:
- Keys: `name`, `is_required`, `is_array`, `description`, `default`.
- Semantics as in the Symfony console documentation above.
- Default types: `null`, `str`, `list`.

Namespaces (observed only: not part of the v1 model, see data-model.md):
- Keys: `id`, `commands` (list of command names).

The JSON shape is produced by the Symfony console descriptor (`JsonDescriptor`),
which is the reference for the format when the documentation does not cover it.
