# Benchmark evidence

- [Fixed and Bayesian baselines](baselines.csv) contain reported values and blank scores for rejected runs.
- [Fixed-schedule rejection reasons](baselines-rejected.json) explain missing fixed results.
- [Bayesian trace](optimiser.json) records every evaluated schedule and the winning result, if any.
- [L-Town sanity result](d1-03-sanity.json) records the original one-zone hydraulic test.
- [Net1 reference replay](reference.json) summarises the corrected score and the original search budget and usage.
- [Recorded programs and decisions](reference/) include the original archive, rescored archive, search log, and usage.
- [L-Town discovery](d3-05.md) compares the live run with the baselines. [Its recorded candidate and usage](ltown-reference/) can be replayed separately.
- [Demand sensitivity](robustness.csv) records accepted counts by method and network. The [figure](../../figures/robustness.png) shows the median and empirical interval among accepted simulations.
