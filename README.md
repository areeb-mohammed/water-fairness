# Water Fairness

[Open the live demo](https://water-fairness-areeb.netlify.app/) to explore six towns, change the closing time and replay precomputed demand scenarios. Use the local app to save reviews.

[Download v0.3.1](https://github.com/areeb-mohammed/water-fairness/archive/refs/tags/v0.3.1.zip) · [Codex Evidence Pack](CODEX_EVIDENCE.md) · [PDF](docs/Codex-Evidence-Pack.pdf) · [Release notes](https://github.com/areeb-mohammed/water-fairness/releases/tag/v0.3.1) · [AGENTS.md](AGENTS.md)

Extract the entire ZIP into a writable folder. On Windows, double-click **Start Water Fairness.cmd**. On macOS or Linux, run `python3.11 run_demo.py` in the extracted folder. Use Python 3.11. The first launch downloads dependencies and verified network inputs. Keep the terminal open. Your browser opens once the app responds. If port 8000 is busy, use the URL printed by the launcher. No API key or model account is required.

![Closing-time slider and town impact](docs/screens/slider-desktop.png)

Water Fairness replays one [L-Town program](runs/summary/ltown-reference/candidates/candidate_001.py) on six networks. It opens all virtual zones from midnight to 19:00. Four networks passed their nominal checks and 798 of 1,200 demand draws passed. See the [results and limitations](docs/finding.md).

### Historical Net1 discovery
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

## Developer setup

For the test suite, use Python 3.11 and GNU Make.

```sh
git clone --branch v0.3.1 https://github.com/areeb-mohammed/water-fairness.git
cd water-fairness
make setup demo
```

The demo checks the benchmark files, evaluates L-Town's fixed schedules and replays the L-Town winner. Open http://127.0.0.1:8000 to select a network. Open Scenarios to replay a draw from 1 to 200. Reports use local simulation data. The app makes no model calls. Prior discovery entries are historical.

Select **Try schedule** to compare all six towns at a shared closing time. The slider uses 48 local simulations per town, from 00:30 to 24:00. The map runs the selected schedule after a short pause. Every preview preserves the recorded program's midnight openings and changes only the closing time. Times outside 18:30–19:30 extend beyond the original search bounds. The exploratory sweep includes Ky8 after the fixed transfer test. It must not be used to select a winner for that test. Rebuild the [preview data](runs/summary/schedule-preview.csv) with `python -m scripts.preview_schedule`.

Run `python -m scripts.single_candidate` to reproduce the [network summaries](runs/summary/single-candidate.csv) and [scenario records](runs/summary/single-draws.csv). Use the project virtual environment. The six source models must be available locally for offline use. Live model calls are disabled by default.

## Scope

This is a benchmark simulation using virtual supply shutoffs. Field valve isolation and operating pressure settings need an independent engineering review. See the [assumptions](docs/assumptions.md) and [metrics](docs/metrics.md). Rejected baseline runs have blank scores and recorded [reasons](runs/summary/baselines-rejected.json).

The simulator adapts published work on pressure-driven withdrawals and storage. The comparison uses conventional fixed schedules, Bayesian timing, and code-level schedule proposals. Data sources and licences are in the [benchmark manifest](data/networks.toml).
