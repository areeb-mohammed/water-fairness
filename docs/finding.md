# One program across six networks

The [L-Town winner](../runs/summary/ltown-reference/candidates/candidate_001.py) opens every virtual zone at midnight and closes all zones at 19:00. The simulation then draws on household storage for five hours. The program ran with the same 300-minute reserve everywhere, without retraining, tuning or new model calls.

| Network | Nominal equity (%) | Draws passed | Median equity (%) | Central 95% (%) |
| --- | ---: | ---: | ---: | ---: |
| L-Town | 100.00 | 200/200 | 89.22 | 87.35–90.84 |
| Ky1 | Rejected | 0/200 | — | — |
| Ky6 | 97.93 | 200/200 | 86.50 | 84.59–88.11 |
| Ky8 | Rejected | 0/200 | — | — |
| Net1 | 100.00 | 200/200 | 100.00 | 100.00–100.00 |
| Net3 | 68.05 | 198/200 | 68.05 | 68.04–68.06 |

[Network summaries](../runs/summary/single-candidate.csv) include nominal withdrawals, lowest-decile service, Gini, pressure and operations. [Individual draws](../runs/summary/single-draws.csv) retain all failures. Each network uses seed 1 and independent lognormal multipliers with log-space spread 0.20. The median and empirical percentiles use accepted draws only. Ky1 failed pressure and solver checks in every draw. Ky8 failed pressure in every draw. Net3 exceeded the volume limit twice.

The fixed program matched all-open equity on L-Town and Net1 and used fewer household withdrawals on that day. It improved on the best recorded Bayesian equity on all four networks that passed, but fell short of all-open on Ky6 and Net3. See the [baseline table](../runs/summary/baselines.csv). L-Town is the source network. Earlier discovery also used Net1, so the Net1 result is a replay check. Only Ky8 was reserved as the original held-out network.

Run `python -m scripts.single_candidate` to reproduce the study. Local replay evaluates a fixed rule. It cannot estimate the effect of model effort or interactive search.

## Historical discovery

In the recorded Net1 discovery, Codex proposed opening the virtual zones together and closing them at a shared cutoff. The program rounds the cutoff to 15-minute intervals and clips it to the supply window. Household storage supplies later demand after shutoff.

The Net1 replay reached full simulated service with lower household withdrawals than all-open. The model begins the next day with fresh benchmark conditions, so the difference does not establish a recurring reduction in source production. The [recorded candidate](../runs/summary/reference/candidates/candidate_001.py), [reference replay](../runs/summary/reference.json), and [fixed baseline](../runs/summary/baselines.csv) provide the evidence.

The [L-Town run](../runs/summary/d3-05.md) also reached full service with a shared cutoff. Its [program](../runs/summary/ltown-reference/candidates/candidate_001.py) aligns the ending interval to a specified storage reserve.

## Held-out Ky8 result

The recorded L-Town program failed the Ky8 pressure check at its default settings. This result applies to one frozen program.

The archive and log review found no discovery run on Ky8. Historical logs mention benchmark configuration and baseline results, so this was a holdout from optimisation, not a blind dataset. The fixed [L-Town program](../runs/summary/ltown-reference/candidates/candidate_001.py) opens all virtual zones at midnight and closes them at 19:00. It reserves the last 300 minutes for household storage. No parameter was adjusted on Ky8.

| Ky8 method | Passed / evaluated | Reason for missing equity |
| --- | ---: | --- |
| Rotation | 0 / 1 | Solver warning |
| Bayesian timing, three seeds | 0 / 150 | Solver warnings on every trial, two also failed pressure |
| L-Town seed 1, fixed defaults | 0 / 1 | Minimum pressure at J-242 was below 0.001 m against the 5 m floor |

For the [200 additional demand draws](../runs/summary/ky8-ltown-sensitivity.csv), every trial failed pressure and 78 also produced solver warnings. No accepted scores exist from which to calculate a median or a 95% equity interval. Run `python -m scripts.transfer_sensitivity` to reproduce this diagnostic. The [baseline logs](../runs/summary/baselines-rejected.json) and [Bayesian traces](../runs/summary/optimiser.json) preserve the comparison.

## Training coverage

The [transfer register](../runs/summary/transfer-partial.csv) distinguishes rejected transfers, failed training and missing trials. All three Ky1 seeds stopped after the reference simulation and two starting schedules. Neither [starting schedule](../runs/summary/parent-checks.csv) cleared the pressure and solver checks. No model call occurred and there was no Ky1 winner to transfer. See the [Ky1 feasibility check](reviews/ky1-feasibility.md).

The original multi-program study has been retired. The single-program study above evaluates transfer of one rule and cannot establish how often independent searches discover a transferable rule.
