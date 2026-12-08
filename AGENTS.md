# Agent instructions

## Absolute rules

- Never commit changes to TDD tests or fixtures. Only a human commits them.
- Every contribution made by an autonomous agent follows spec-driven development: the
  specification in `specs/<NNN-feature>/` is written and reviewed before any implementation.

## Repository layout

- Ansible collection `nextcloud.admin`. Modules in `plugins/modules/`, shared code in `plugins/module_utils/`, `plugins/action/run_occ.py`, roles in `roles/`.
- Core execution code: `module_utils/nc_tools.py` (`run_occ`, `run_php_inline`), `module_utils/server.py` (`NCServer`, which runs `occ status` at init).
- Unit tests: `tests/unit/`. Integration playbooks: `tests/nextcloud_*.yml`. Molecule scenario: `extensions/molecule/default/`.
- Modules run remotely on the Nextcloud host: `module_utils` may only use the standard library and `ansible.module_utils`.
- `specs/` (feature specs), `.specify/` (Spec Kit), `.opencode/`, `AGENTS.md` and `tests/` are listed in `build_ignore` in `galaxy.yml`. Keep it in sync when adding top-level dev-only directories.
- `.opencode/` is ignored by `.gitignore` except `.opencode/commands/` (shared Spec Kit commands). Local OpenCode state there may hold credentials.
- `.specify/` is not in `.gitignore`. Decide explicitly what to commit.

## Specifications

- Project-wide constraints: `.specify/memory/constitution.md`.
- Feature specs: `specs/<feature>/` (`spec.md`, `plan.md`, `tasks.md`, ...).

## Commands

- Lint (CI runs these): `yamllint -c .yamllint.yml .` and `ansible-lint`.
- Formatting: `black` (pre-commit hook). Typing: `pyrightconfig.json`, `standard` mode.
- Sanity and unit tests (CI): `ansible-test sanity --requirements`, `ansible-test units --coverage --requirements`.
  Sanity ignores are per Ansible version: `tests/sanity/ignore-<version>.txt`.
- Molecule (CI, needs Docker or Podman): `molecule test`, distro set with `MOLECULE_DISTRO` (default `debian13`).
- `pre-commit install` enables the hooks (see `CONTRIBUTING.md`).
