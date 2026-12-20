# Metric and hydraulics review

| Finding | Evidence | Disposition |
| --- | --- | --- |
| A replay with zero supply could claim full delivery. | An input with 100 m³ demanded and delivered, 0 m³ supplied, and pressure within bounds passed the old limit check. Normal candidates cannot write simulation results. | A water balance check and regression test now reject the inconsistency. |
| The household model missed EPANET's default demand pattern. | Net3 junction 101 has a 190 GPM base demand and uses the global pattern. The old household calculation reported 1,035.42 m³ per day. The corrected total is 1,107.46 m³. | The simulator now inherits the global pattern for unassigned demand categories. Historical and rescored discovery archives are kept separately. |
| Demand scenarios also changed storage size. | Storage capacity was derived from scenario-scaled demand. | The capacity now comes from nominal base demand. |
| Pump and disconnection warnings could go unrecorded. | EPANET reported insufficient head under doubled demand. The pressure floor also rejected this example. | These warnings now invalidate results. |
| A candidate can special-case the training benchmark. | An all-open rule for Net1 with an empty schedule elsewhere achieves perfect Net1 service in simulation. | Transfer claims require a fixed program tested on Ky8. |
| Higher minimum service can coincide with less total delivery. | Two nodes demand 1 and 1,000 m³. Changing the deliveries from 0.5 and 1,000 m³ to 0.6 and 600 m³ raises minimum service while reducing total delivery. | The comparison reports service and total supply separately. |

Schedule endpoints can change the hydraulic step size for the whole day. This can affect runtime and results close to a threshold. The check on corrected Net1 found about 0.003 m³ difference between one-minute and 15-minute hydraulic steps for the same all-open schedule.
