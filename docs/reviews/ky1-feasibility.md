# Ky1 training schedule feasibility

The published University of Kentucky Ky1 model was evaluated with the project's existing zones and limits. [Source model](https://www.uky.edu/WDST/SystemPages/1System_Page_Kentucky1.html)

## Nominal timing check

We tested a one-hour supply window starting every two hours. At each start, we opened all four zones together or opened one zone at a time. All 60 schedules produced hydraulic warnings. Every window that opened zone 1 also failed the 5 m pressure floor at junction J-3287. Its highest recorded minimum with zone 1 alone was 0.268 m. These results cover the tested windows.

## Model sensitivity

Three schedules were repeated with up to 500 solver trials and damping at 0.01. This removed the warnings in these runs. The existing refill factor of 3.0 still produced low pressure. The table shows the scheduled case that gives each zone a separate hour from 20:00 to midnight.

| Maximum withdrawal relative to current demand | Minimum head (m) | Schedule accepted |
| ---: | ---: | --- |
| 3.0 | 0.265 | No |
| 2.0 | 0.990 | No |
| 1.5 | 2.44 | No |
| 1.15 | 4.844 | No |
| 1.10 | 5.366 | Yes |
| 1.0 | 6.604 | Yes |

The staggered run at 1.10 delivered some water to all 797 demand nodes. Its lowest-served node received 2.8% of its daily demand. At 1.0, households request only their current demand. Both factors change the supply behaviour under study. Adopting a lower factor for training would require a separately justified modelling change and new comparisons. The nominal Ky1 training run remains blocked.

The [timing and sensitivity CSV](../../runs/summary/ky1-feasibility.csv) records the schedules, pressures, delivery counts and rejection reasons. Run `python -m scripts.ky1_feasibility` to reproduce it.
