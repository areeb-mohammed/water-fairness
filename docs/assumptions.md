Hydraulic modelling assumptions and departures from published methods.

## Intermittent supply

The benchmark inputs describe pressurised networks operated continuously. The simulator applies daily supply windows to them for research use.

[Abhijith et al. (2023)](https://doi.org/10.2166/hydro.2023.022) combine EPANET 2.2 with a separate solver for household connections, storage and pumping. We use their fill-and-draw concept in EPyT. We could verify the published method and pseudocode, but found no official installable release of EPyT-IWS.

- Each demand junction represents an aggregate household storage volume. Storage starts empty and holds six hours of nominal base demand. Water arriving during supply can meet current demand and fill storage. Later demand draws down storage.
- Demand follows the original input patterns, scaled by the scenario if supplied. The maximum withdrawal rate is three times current demand, reduced when storage is nearly full. EPANET pressure-driven demand uses a minimum of 0 m and a full-demand head of 15 m with exponent 0.5.
- The model has one storage volume per demand junction. It omits private pumps, separate sumps and overhead tanks, connection-pipe hydraulics, tank water levels and carryover between days.
- Demand categories without an explicit pattern inherit the EPANET default pattern when one is configured. Demand scenarios change withdrawal needs while leaving installed household capacity fixed.
- Pipe flow uses EPANET's pressurised equations, including the model's source and municipal tank conditions. The model omits empty-pipe filling, draining, air, transients and water quality.
- The solver takes intervals of at most 15 minutes and aligns them with minute-based supply boundaries and input demand patterns. The supplied volume measures withdrawals at demand-node connections. Delivered volume measures consumption from those withdrawals and storage.

## Supply zones

NetworkX partitions the undirected benchmark graph by distance in links. The first seed is the demand node nearest a reservoir. Each subsequent seed is the demand node farthest from the nearest existing seed. Distance to a reservoir and node ID break ties. A nearest-seed cell defines each zone. Its closest boundary pipe to a reservoir is recorded as a map reference. If there is no boundary pipe, the closest boundary link is recorded instead.

The meshed networks can have several feeds across a cell boundary. The simulator models a virtual shutoff that gates withdrawals in each cell while retaining the original distribution paths. Field isolation requires a separate hydraulic and topology review.

## Fixed baseline results

The full-day all-open and equal-slot rotation schedules satisfy the research limits on L-Town, Ky6, Net1 and Net3. The nominal runs on Ky1 and Ky8 include pressure or hydraulic convergence failures. [Rejected rows](../runs/summary/baselines-rejected.json) retain the reasons and have blank scores. In a pre-review solver sensitivity check, additional hydraulic iterations resolved convergence warnings on these four fixed schedules. It still found pressure below the configured 5 m floor on both Ky1 schedules and on Ky8 all-open.

## Timing search

[The 2024 volume-driven flow-control study](https://www.sciencedirect.com/science/article/abs/pii/S2210670724004402) uses Bayesian optimisation to choose flow-control-valve schedules. This baseline uses Optuna TPE, one open interval per zone, a 15-minute grid and virtual binary shutoffs. It keeps the separate research simulator and shortfall objective documented above. Every seed starts with all zones open for the first half of the allowed window. Rejected simulations consume an evaluation and receive the lowest objective value.

## Demand sensitivity

Robustness runs multiply each positive-demand junction by a seeded, independent lognormal factor. The factor has median 1 and log-space standard deviation 0.20. This keeps demands positive and represents multiplicative scenario uncertainty. The same draw is used for each method on the same benchmark. Reported intervals describe accepted simulations. Rejection counts show pressure, volume and convergence failures separately.
