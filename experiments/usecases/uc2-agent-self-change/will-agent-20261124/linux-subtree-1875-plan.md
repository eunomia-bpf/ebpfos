# Case 2: kept proposal 1875 on the Linux-subtree build (RQ7), plan written before the first pair

Coordinator, 2026-11-27. The kept proposal of cohort 1875 (idmap-single-id-count1, `map_id_range_up`, median -16.950 s on the libbpf build) is timed on a second real build: the `linux` workload of `experiments/perf/attribution/compilation.py`, which builds `tools/lib/api` of the Linux source tree with make -j4 inside the same guest root. This is the "kernel subtree input" row that RQ7 lists as open, not a rerun of 1875.

Command: the 1875 command unchanged except `--build-workload linux` and the run name (same package, image native, scope from start, verified tiers, build cgroup path, data disk, five pairs).

Keep rule, stated now (operator rule 9b2312e512): keep when the median of the five candidate-minus-control paired build times is below zero and the integrity and publication/restoration checks pass. Host load is reported beside each pair; nothing else gates the result. One run.

## Result (job 2010, run 20261127-coord-idmap-count1-linux-subtree-five-pairs)

| Pair | Control build s | Candidate build s | Candidate − control s | Host load1 max (control / candidate) |
|---|---|---|---|---|
| 0 | 1.048485 | 1.179345 | +0.130860 | 4.73 / 6.46 |
| 1 | 1.135929 | 1.093188 | −0.042741 | 5.44 / 7.28 |
| 2 | 1.251575 | 5.221849 | +3.970273 | 7.62 / 6.97 |
| 3 | 1.683971 | 2.379602 | +0.695631 | 4.22 / 4.59 |
| 4 | 1.668723 | 1.533414 | −0.135309 | 4.20 / 4.48 |

Median paired difference +0.130860 s: not kept under the rule above. All ten builds returned 0 with the library ELF and validation checks 0. The Linux-subtree build is short (about 1.1 s of make -j4 for tools/lib/api), so one slow candidate window (pair 2, +3.97 s) dominates the mean; the median rule reads it as one of five. Raw output is in `raw/usecase-applications/20261127-coord-idmap-count1-linux-subtree-five-pairs/` (pairs.csv, per-pair build-metrics.json and contention.json).
