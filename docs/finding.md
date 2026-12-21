# Schedule finding and transfer

In the recorded Net1 discovery, Codex proposed opening the virtual zones together and closing them at a shared cutoff. The program rounds the cutoff to 15-minute intervals and clips it to the supply window. Household storage supplies later demand after shutoff.

The Net1 replay reached full simulated service with lower household withdrawals than all-open. The model begins the next day with fresh benchmark conditions, so the difference does not establish a recurring reduction in source production. The [recorded candidate](../runs/summary/reference/candidates/candidate_001.py), [reference replay](../runs/summary/reference.json), and [fixed baseline](../runs/summary/baselines.csv) provide the evidence.

The [L-Town run](../runs/summary/d3-05.md) also reached full service with a shared cutoff. Its [program](../runs/summary/ltown-reference/candidates/candidate_001.py) aligns the ending interval to a specified storage reserve.

Ky8 remains outside discovery. The required transfer experiment uses fixed programs trained on L-Town, Ky1 and Ky6 with three seeds each. The complete training matrix remains unavailable. There is no verified transfer result or associated robustness interval.

The [Ky1 feasibility check](reviews/ky1-feasibility.md) records which schedule timings and household withdrawal assumptions were tested before attempting live training.
