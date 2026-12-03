## How to contribute to this ansible role
### Install 'pre-commit' dependency

To enable automatic checks (like code linting) beforey each commit it is advised to install ***pre-commit***:

Install it to your environment: 

`~/ansible_nextcloud$ pip install pre-commit` (for more options see [here](https://pre-commit.com/#installation))

Enable pre-commit within the repo: 

`~/ansible_nextcloud$ pre-commit install`

(Optional) Run complete check once: 

`~/ansible_nextcloud$ pre-commit run --all-files`

### Spec-driven development

Autonomous LLM agents must work in spec-driven development (SDD) for every contribution:
write the specification in `specs/<NNN-feature>/` (`spec.md`, `plan.md`, `tasks.md`) and get
it reviewed before any implementation. Project-wide principles are in
`.specify/memory/constitution.md`.

For human contributors, SDD is recommended for any Python development in the collection
(modules, module utilities, filters, callbacks, etc.) but is not mandatory.

The `.specify/` directory is managed by [Spec Kit](https://github.com/github/spec-kit):
do not edit its scripts or templates by hand.

The Spec Kit lint exclusions (`.specify/` in `.pre-commit-config.yaml` and `.ansible-lint`)
keep these upstream files unchanged. Shared OpenCode slash commands live in
`.opencode/commands/`; other files in `.opencode/` are local and must not be committed.