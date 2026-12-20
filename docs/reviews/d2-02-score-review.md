# Score and limits review

Reviewed the scoring code against [the specification](../metrics.md) and [Kurian et al. (2023)](https://doi.org/10.2166/ws.2023.268).

## 1. Recorded valve operations can disagree with the schedule

**Severity:** Medium for replayed or imported results. A result reporting two operations can be paired with an empty schedule. The time and per-zone checks accept that pair if the pressure and volume are within limits.

Require the simulator's operation count to match the two operations represented by each schedule entry. The expected-failure test records the inconsistent example.

## 2. Worst service and equal service answer different questions

**Severity:** Medium for reporting. Two nodes receiving 40% each have a Gini of zero and equity of 0.40. The worst-shortfall objective in the paper and the project's equal-ratio expectation cannot both assign this case a perfect primary score.

Keep the paper's minimum-ratio score and show the Gini separately. Score zero supply as zero equity and retain zero-demand junctions only in hydraulic data.

## 3. Pressure coverage is limited to positive withdrawal steps

**Severity:** Medium for interpretation. The current result has one pressure minimum per junction, measured at steps with positive withdrawals. It cannot be used to infer the minimum for an entire zone at times when a household tank is full or flow has stopped.

State this scope in the metrics. Field use would require measuring pressure across every scheduled window and verifying actual valve isolation.
