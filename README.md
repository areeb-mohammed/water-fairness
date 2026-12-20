# Water Fairness

Water Fairness compares simulated supply schedules for intermittent water networks.
<!-- results:start -->
On Net1, discovery reached 100.0% equity in 18 hydraulic evaluations. Rotation reached 15.0%, the best Bayesian run reached 91.7%, and all-open reached 100.0%. Household withdrawals were 6,695.6 m³ for discovery and 7,495.1 m³ for all-open.
<!-- results:end -->

| Criterion | Evidence |
| --- | --- |
| Lifecycle | [Lifecycle log](docs/lifecycle.md), [CI](.github/workflows/ci.yml), [nightly check](.github/workflows/nightly.yml) |
| Codex fit | [Skill, router and discovery](docs/codex-usage.md), [recorded Net1 run](runs/summary/reference/log.md), [fit experiment](docs/fit-experiment.md) |
| Model discipline | [Routing and usage evidence](docs/model-discipline.md) |
| Working result | [Baseline comparison](runs/summary/baselines.csv), [demand sensitivity](figures/robustness.png), [replay evidence](runs/summary/reference.json), [interface screens](docs/screens/) |
| Originality | [Prior work](docs/originality.md), [finding and transfer status](docs/finding.md) |

## Run the demo

Python 3.11 and GNU Make are required.

```sh
git clone https://github.com/areeb-mohammed/water-fairness.git
cd water-fairness
make setup demo
```

The demo fetches checked benchmark files, evaluates L-Town's fixed schedules and replays the Net1 discovery archive. It serves the interface at http://127.0.0.1:8000. Replay works without an API key.

For a new model-assisted search, sign in to the Codex CLI, run `make profiles`, then run `python -m wf.discover --network Net1 --budget-evals 100 --seed 1` with the project virtual environment's Python. The token log records API list-rate estimates and is separate from actual subscription billing.

## Scope

This is a benchmark simulation using virtual supply shutoffs. Field valve isolation and operating pressure settings need an independent engineering review. See the [assumptions](docs/assumptions.md) and [metrics](docs/metrics.md). Rejected baseline runs have blank scores and recorded [reasons](runs/summary/baselines-rejected.json).

The simulator adapts published work on pressure-driven withdrawals and storage. The comparison uses conventional fixed schedules, Bayesian timing, and code-level schedule proposals. Data sources and licences are in the [benchmark manifest](data/networks.toml).
