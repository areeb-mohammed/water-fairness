Project stages and their evidence.

| Stage | Proof | Status |
| --- | --- | --- |
| CI | [GitHub Actions workflow](../.github/workflows/ci.yml) | Configured |
| Data | [Benchmark manifest](../data/networks.toml) and [network tests](../tests/test_networks.py) | Source files and SHA-256 recorded |
| Core build | [EPyT simulator](../wf/sim.py) and [L-Town sanity run](../runs/summary/d1-03-sanity.json) | Net1 and L-Town checks passed |
| Design | [Supply zone assumptions](assumptions.md#supply-zones) and [zone checks](../tests/test_zones.py) | Simulated withdrawals grouped and checked |
| Spec and metric | [Metrics and limits](metrics.md) and [property checks](../tests/test_score.py) | Published objective checked locally |
| Review | [Score and limits review](reviews/d2-02-score-review.md) | Human sign-off pending |
