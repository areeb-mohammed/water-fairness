# Schedule finding and transfer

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

L-Town seeds 2 and 3 and Ky6 seeds 1 through 3 still require live discovery. No conclusion about the full set of programs follows from this individual rejection.
