# Model discipline

| Task | Model | Effort | Reason |
| --- | --- | --- | --- |
| Mutate | GPT-6.1 Terra | Low | Change one parameter or rule in a known strategy. |
| New family | GPT-6.3 Astra | High | Propose a different use of schedule timing or storage. |
| Diagnose | GPT-6.3 Astra | Medium | Interpret failures and choose one next step. |
| Report | GPT-6.1 Terra | Low | Summarise fixed run facts. |

The router raises effort after two consecutive failed attempts and checks the estimated next call against the budget. [Model configuration](../data/models.toml) records the API prices used for estimates. The [reference usage ledger](../runs/summary/reference/usage.csv) records measured token counts.

The experiment comparing fixed efforts and the routed setup still needs live L-Town runs. There is no measured savings claim.
