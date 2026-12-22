# Codex fit experiment

The recorded L-Town loop reached 100% equity, but the data cannot yet distinguish the effect of interactive testing from a single model reply.

The [partial results](../runs/summary/fit-partial.csv) cover seven of 18 planned runs. The [Bayesian traces](../runs/summary/optimiser.json) account for 300 hydraulic evaluations, all accepted. Each seed had a 50-evaluation ceiling.

| Network and method | Seeds | Median equity | Median lowest tenth | Median elapsed (s) |
| --- | ---: | ---: | ---: | ---: |
| L-Town Bayesian | 3 | 64.87% | 64.87% | 123.87 |
| Ky6 Bayesian | 3 | 81.89% | 83.22% | 47.05 |
| L-Town interactive loop | 1 | 100% | 100% | Unrecorded |

The [L-Town archive](../runs/summary/ltown-reference/archive.json) reached the target in 18 evaluations. Its one proposal passed on the first check. The [usage ledger](../runs/summary/ltown-reference/usage.csv) records 328,268 input and 2,048 output tokens at an estimated $0.753. This historical run exceeded the original token limit. No elapsed time was logged for the complete run. Bayesian acceptance counts individual timing trials, while loop acceptance counts first checks of proposed programs.

Run `python -m scripts.experiments both --offline` to assemble the available evidence without calling a model. The [single-program study](finding.md) replaces further live trials in the current scope. The eleven unrun fit trials are excluded from this comparison.
