---
name: evolve-schedule
description: Write and test a small Water Fairness candidate program for the hydraulic discovery loop.
---

# Evolve schedule

Define PARAMS as a dictionary of named numeric bounds. Define schedule(net, params) to return a list of (zone_id, opening_minute, closing_minute) tuples in the daily supply window. The network provides immutable zone IDs, demands in m³, mean elevations in m, source distances in links, the supply window, and the daily budget.

The validator accepts selected names from math, itertools, dataclasses, and wf.types. Keep one interval per zone and stay within 300 lines.

Run python -m wf.try <candidate.py> --network <name> through the project virtual environment. The worst-zone output is sorted by delivered share of demand. Adjust one idea, check the limits again, and explain the idea and the last test in plain language.
