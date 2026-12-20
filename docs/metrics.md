Equity metrics, units, and schedule limits.

## Node supply and equity

Only junctions with positive daily demand enter the score. The supply ratio is delivered volume divided by demand, capped at 1. Both volumes use m³ per day.

[Kurian et al. (2023), section 2.3 and equation 6](https://doi.org/10.2166/ws.2023.268) minimise the maximum relative shortfall. We report its complement as equity, so higher is better. An equity of 0.65 means every demand node received at least 65% of its daily demand. Equal partial supply has zero inequality by Gini and equity equal to the shared supply ratio. Full supply to every node gives equity 1.

The secondary score is the demand-weighted mean supply ratio among the worst-served 10% of nodes, rounding the number of nodes up. If several nodes tie at the cutoff, include their demand proportionally to the remaining places. Gini measures the dispersion of the ratios and serves the report. Gini is zero for equal ratios, including equal zero supply. A result with no positive demand has no score.

## Limits

Reject schedules that exceed the network's configured daily volume in m³, record a served-node pressure below its floor in m of head, use over two operations in a zone, or contain supply outside the allowed minutes from midnight. An opening and its closing count as two operations.

Results with an EPANET imbalance or instability warning are rejected before scoring.
The result's operation count must agree with the schedule. The reported pressure is the minimum at steps with positive withdrawal.
Delivered volume cannot exceed supplied volume by more than 0.1%. Pump capacity and disconnection warnings also invalidate a run.

The numeric limits are research inputs for these benchmarks. They do not represent service requirements or operating instructions for a utility.
