# Data model

Plain dataclasses, frozen and with slots, so the specs are immutable and light:
https://docs.python.org/3/library/dataclasses.html

- `OptionSpec`: `name` (CLI name), `shortcut: str | None`, `value: ValueMode`,
  `repeatable: bool`, `default: str | bool | int | list[str] | None`.
- `ArgumentSpec`: `name`, `required: bool`, `variadic: bool`,
  `default: str | list[str] | None`.
- `CommandSpec`: `name`, `hidden: bool`, `arguments: tuple[ArgumentSpec, ...]`,
  `options: dict[str, OptionSpec]` keyed by the name without dashes.
- Namespaces: mapping from namespace id to a tuple of command names.

Typing choices:
- `X | Y` unions in annotations: https://docs.python.org/3/library/stdtypes.html#types-union
- `ValueMode` as an enum with three members, since the three modes are mutually
  exclusive and the two booleans of the JSON are redundant:
  https://docs.python.org/3/library/enum.html (`StrEnum`, Python 3.11+)
- `tuple[...]` for sequences that must not change after parsing.

`description`, `usage` and `help` are not part of the model yet (see Open Issues in `spec.md`).
