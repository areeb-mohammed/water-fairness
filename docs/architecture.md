# Architecture

```mermaid
flowchart LR
    N[Verified network files] --> S[EPyT simulation]
    Z[Supply zones and schedule] --> S
    S --> L[Limits and equity score]
    L --> A[Archive and replay]
    A --> R[Router and usage log]
    R --> C[Codex schedule proposal]
    C --> T[Candidate checks and tuning]
    T --> S
    L --> M[Metric and hydraulics review]
    A --> W[Run maps and reports]
    W --> H[Human simulation review]
    H --> O[Printable operator schedule]
```

**Inputs.** The network manifest records origins and SHA-256 hashes. Zone files group demand nodes and reference boundary links.

**Simulation.** EPyT solves pressure-driven flow. Per-junction storage receives inflow during supply and serves later demand.

**Evaluation.** Limits reject invalid schedules before scoring. Equity identifies the lowest service ratio, with the lower decile used for tie-breaking.

**Discovery.** Codex proposes a schedule program from archive evidence. The router selects a model and records usage. Optuna tunes the program within a shared hydraulic evaluation budget.

**Review.** Metric and hydraulic reviewers check for score loopholes and physical limitations. The HTTP interface shows observed values and records a human simulation review. Field isolation needs separate verification.
