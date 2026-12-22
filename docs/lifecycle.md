Project stages and their evidence.

[Commit trailer counts](../runs/summary/lifecycle.csv) record the Git revision and the share of commits with a Codex task label for each stage.

| Stage | Proof | Status |
| --- | --- | --- |
| CI | [GitHub Actions workflow](../.github/workflows/ci.yml) | Configured |
| Data | [Benchmark manifest](../data/networks.toml) and [network tests](../tests/test_networks.py) | Source files and SHA-256 recorded |
| Core build | [EPyT simulator](../wf/sim.py) and [L-Town sanity run](../runs/summary/d1-03-sanity.json) | Net1 and L-Town checks passed |
| Design | [Supply zone assumptions](assumptions.md#supply-zones) and [zone checks](../tests/test_zones.py) | Simulated withdrawals grouped and checked |
| Spec and metric | [Metrics and limits](metrics.md) and [property checks](../tests/test_score.py) | Published objective checked locally |
| Review | [Score and limits review](reviews/d2-02-score-review.md) | Human sign-off pending |
| Discovery | [Live Net1 run](../runs/summary/reference/log.md) and [usage ledger](../runs/summary/reference/usage.csv) | Recorded and rescored after review |
| Testing | [Test suite](../tests/), [screen checks](screens/axe.json), and [print sample](screens/schedule-a4.pdf) | Local checks recorded |
| Hydraulic review | [Metric and hydraulics findings](reviews/d4-01-red-team.md) | Default demand pattern and replay validation fixed |
| Demand sensitivity | [Scenario outcomes](../runs/summary/robustness.csv) and [interval figure](../figures/robustness.png) | Accepted nominal schedules evaluated across demand scenarios |
| Deploy | [Netlify demo](https://water-fairness-areeb.netlify.app/) and [local demo](../scripts/demo.py) | Public replay uses precomputed results. Reviews stay local. |
| Operate | [Nightly workflow](../.github/workflows/nightly.yml) and [triage prompt](automation-triage.md) | Workflow supplied and scheduled execution pending |
| Maintain | [Change log](../CHANGELOG.md), [judge review](reviews/d7-02-judge-review.md), and [result checks](../scripts/check_numbers.py) | Local evidence available and incident pending |

## Rebuild the public demo

With the local demo inputs installed, start with fresh output paths under `.venv` for `netlify-maps` and `netlify-site`. Run these commands from the repository root with the project environment active.

```sh
python -m scripts.netlify_maps
python -m scripts.export_netlify
python -m scripts.check_netlify
```

Publish only `.venv/netlify-site` on Netlify after the checks pass. Regenerate the maps whenever the results change.
