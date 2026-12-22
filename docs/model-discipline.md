# Model discipline

| Task | Model | Effort | Reason |
| --- | --- | --- | --- |
| Mutate | GPT-6.1 Terra | Low | Change one parameter or rule in a known strategy. |
| New family | GPT-6.3 Astra | High | Propose a different use of schedule timing or storage. |
| Diagnose | GPT-6.3 Astra | Medium | Interpret failures and choose one next step. |
| Report | GPT-6.1 Terra | Low | Summarise fixed run facts. |

The router raises effort after two consecutive failed attempts and checks the estimated next call against the budget. [Model configuration](../data/models.toml) records the API prices used for estimates. The [reference usage ledger](../runs/summary/reference/usage.csv) records measured token counts.

The first live L-Town call exceeded the original token cap before post-call usage was available. Subsequent runs reserve a larger token estimate based on the measured call and record any overrun. The reservation estimates cached input. The reported token and cost checks stop further calls after an overrun.

## Effort comparison

The [L-Town ledger](../runs/summary/ltown-reference/usage.csv) shows one high-effort new-family call. That program reached the target before the first mutation. No mutation effort was exercised, so this observation cannot distinguish low, medium and high mutation effort.

The planned experiment assigns three seeds to each of four configurations. Three configurations override only mutation effort and one uses maximum effort for every task. The comparison with normal routing also requires the three routed L-Town runs from the fit study. Report how often a mutation actually ran before attributing any change to effort. The [single-program study](finding.md) used zero additional model calls. The twelve effort overrides were excluded from this scope, so there is no measured savings claim.
