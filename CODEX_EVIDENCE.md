# Codex Evidence Pack

**Water Fairness · v0.3.0 · 22 December 2026**

[Runnable release](https://github.com/areeb-mohammed/water-fairness/releases/tag/v0.3.0) · [Commit history](https://github.com/areeb-mohammed/water-fairness/commits/v0.3.0/) · [Project instructions](AGENTS.md) · [Session ledger](docs/sessions.csv)

One program discovered on L-Town opens all virtual zones at midnight and closes them at 19:00. The same program passed nominal limits on four of six networks and passed 798 of 1,200 demand scenarios. The release runs locally without a model account.

## What Codex did

The development ledger identifies **GPT-6** for build and review sessions. Effort labels below come from that ledger. Commit links identify changes. They do not independently establish which model wrote each line. Runtime calls have separate usage records.

| Stage | Recorded work and effort | Inspect the evidence |
| --- | --- | --- |
| Rules and setup | Project instructions, Python package and CI. D1-01 medium. | [Rules](AGENTS.md) · [Setup commit](https://github.com/areeb-mohammed/water-fairness/commit/408bc22) |
| Data and hydraulics | D1-02 to D1-04, medium and high. Verified publisher files, simulated storage and grouped demand nodes. | [Manifest](data/networks.toml) · [Assumptions](docs/assumptions.md) · [Simulator](wf/sim.py) |
| Scoring and baselines | D2-01 to D2-05, low through xhigh. Reviewed maximum shortfall, validated operation counts and ran fixed and Bayesian baselines. | [Metric](docs/metrics.md) · [Review](docs/reviews/d2-02-score-review.md) · [Fix](https://github.com/areeb-mohammed/water-fairness/commit/7ee3481) · [Baseline data](runs/summary/baselines.csv) |
| Program discovery | D3-01 to D3-05, low through high. Implemented the candidate contract, recorded proposals, tested hydraulic feasibility and tuned parameters. | [Skill](.agents/skills/evolve-schedule/SKILL.md) · [Prompt](prompts/new_family.md) · [Loop](wf/discover.py) · [Evaluation limit](wf/evaluation_budget.py) |
| Review and transfer | D4-01 to D4-05, medium and high. Reviewed scoring exploits, corrected inherited demand patterns and evaluated a frozen rule on six networks. | [Review findings](docs/reviews/d4-01-red-team.md) · [Transfer](docs/finding.md) · [Draws](runs/summary/single-draws.csv) |
| Interface and decisions | D5-01 to D5-05, low through high. Built maps, schedule review, printable reports and exploratory closing times. | [Slider commit](https://github.com/areeb-mohammed/water-fairness/commit/ab005ad) · [Screens](docs/screens/) · [Accessibility results](docs/screens/axe.json) |
| Reproduction and maintenance | D6 and D7. Local launcher, offline checks, packaging and xhigh review of claims. | [Launcher](run_demo.py) · [Lifecycle audit](runs/summary/lifecycle.csv) · [Nightly configuration](.github/workflows/nightly.yml) · [Review](docs/reviews/d7-02-judge-review.md) |

## Model calls with measured usage

Both historical runs used **gpt-6.3-astra**, high effort, for one `new_family` call each. Cached tokens are included in input. The estimates use the [project rates](data/models.toml) and do not represent invoices.

| Network | Input | Cached | Output | Estimated USD | Hydraulic evaluations | Evidence |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Net1 | 172,703 | 156,330 | 1,152 | 0.239596 | 18 of 100 | [Usage](runs/summary/reference/usage.csv) · [Program](runs/summary/reference/candidates/candidate_001.py) · [Log](runs/summary/reference/log.md) |
| L-Town | 328,268 | 304,066 | 2,048 | 0.753365 | 18 of 50 | [Usage](runs/summary/ltown-reference/usage.csv) · [Program](runs/summary/ltown-reference/candidates/candidate_001.py) · [Log](runs/summary/ltown-reference/log.md) |

Net1 was [rescored after review](runs/summary/reference/archive.json). The [original archive](runs/summary/reference/original-archive.json) is preserved. The L-Town call exceeded the original token reservation. The [budget review](docs/model-discipline.md) records the change. Neither run reached a mutation step.

The [router](wf/router.py) also configures GPT-6.1 Terra at low effort for mutation and reporting, and GPT-6.3 Astra at medium effort for diagnosis. The two ledgers above do not show live use of those routes. The current demo generates reports locally. [Integration tests](tests/test_discover.py) use a local test double.

## Reproduce the evidence

1. Extract the release, open its folder and run `python run_demo.py` with Python 3.11. Use `py -3.11 run_demo.py` on Windows. The first run requires internet for dependencies and verified network inputs.
2. Open [the local slider](http://127.0.0.1:8000/#schedule-lab). Select L-Town and move the cutoff from 19:00 to 12:00. Least-served daily supply falls from 100.0% to 64.9%. The [288 previews](runs/summary/schedule-preview.csv) are exploratory. They do not change the reference program.
3. Inspect [nominal results](runs/summary/single-candidate.csv) and the [fixed program](wf/frozen.py). Ky1 and Ky8 failed pressure checks. No rejected score contributes to an equity interval.
4. For a numerical check, run `.venv/bin/python -m scripts.check_numbers` from the extracted folder. Windows uses `.venv\Scripts\python.exe`. For the engineering suite, run `make setup check` with GNU Make and Python 3.11.

## Limits of this submission

This release is a local research simulation. It has no operator sign-off or verified field isolation. The [fit comparison](docs/fit-experiment.md) is partial. The single-program scope excludes further paid comparison runs and cannot establish savings from routing. The nightly workflow is configuration evidence only. There is no staged incident or hosted service claim.
