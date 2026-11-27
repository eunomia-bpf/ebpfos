# Case 2: kept proposal 1875 on the Linux-subtree build (RQ7), plan written before the first pair

Coordinator, 2026-11-27. The kept proposal of cohort 1875 (idmap-single-id-count1, `map_id_range_up`, median -16.950 s on the libbpf build) is timed on a second real build: the `linux` workload of `experiments/perf/attribution/compilation.py`, which builds `tools/lib/api` of the Linux source tree with make -j4 inside the same guest root. This is the "kernel subtree input" row that RQ7 lists as open, not a rerun of 1875.

Command: the 1875 command unchanged except `--build-workload linux` and the run name (same package, image native, scope from start, verified tiers, build cgroup path, data disk, five pairs).

Keep rule, stated now (operator rule 9b2312e512): keep when the median of the five candidate-minus-control paired build times is below zero and the integrity and publication/restoration checks pass. Host load is reported beside each pair; nothing else gates the result. One run.
