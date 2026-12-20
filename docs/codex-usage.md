Where Codex is used and how its work is checked.

- The [evolve-schedule skill](../.agents/skills/evolve-schedule/SKILL.md) provides the candidate contract and local test command.
- [Task routing](../wf/router.py) selects a model and effort for mutations, new strategies, diagnoses and reports. [Profiles](../codex-profiles/) configure Codex CLI. Prices in the [model manifest](../data/models.toml) are API list-rate estimates.
- [Discovery](../wf/discover.py) records the parent, prompt result, parameter search and usage. A [shared evaluation ledger](../wf/evaluation_budget.py) counts calls from the search and from Codex's command-line checks.
- [Recorded CLI tests](../tests/test_router.py) and a [fake-Codex discovery test](../tests/test_discover.py) check the integration without making a model call.
