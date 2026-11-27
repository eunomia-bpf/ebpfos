# Case 2: kept proposal 1875 on a full Linux kernel build (RQ7), plan written before the first pair

Coordinator, 2026-11-27. The kept proposal of cohort 1875 (idmap-single-id-count1, `map_id_range_up`) timed on a full kernel build: the new `linux-kernel` workload of `experiments/perf/attribution/compilation.py` builds the official linux-7.1.8 release with `make tinyconfig` and then `make -j4 vmlinux` inside the guest root, from the workload disk `/workspaces/store/linux-build-workload-20261127/workload-data.ext4` (README.md there: unchanged compilation root, six official Ubuntu tool packages, kernel.org tarball; no copy of the repository kernel). The Linux-subtree run (2010, tools/lib/api, about 1.1 s per build) was too short to stand for a kernel build.

Command: the 1875 command unchanged except `--build-workload linux-kernel`, `--build-data-disk` the new disk, and the run name. Five pairs.

Keep rule, stated now (operator rule 9b2312e512): keep when the median of the five candidate-minus-control paired build times is below zero and the integrity and publication/restoration checks pass. Host load is reported beside each pair; nothing else gates the result. One run.

## Result (job 2011, run 20261127-coord-idmap-count1-linux-kernel-five-pairs)

| Pair | Control build s | Candidate build s | Candidate − control s | Host load1 max (control / candidate) |
|---|---|---|---|---|
| 0 | 187.552982 | 185.979854 | −1.573127 | 9.45 / 4.89 |
| 1 | 177.679443 | 183.475575 | +5.796132 | 6.00 / 5.02 |
| 2 | 202.091222 | 186.444257 | −15.646966 | 6.71 / 6.11 |
| 3 | 204.077997 | 221.871616 | +17.793619 | 6.64 / 7.96 |
| 4 | 325.124101 | 187.689918 | −137.434183 | 17.03 / 13.08 |

Median paired difference −1.573127 s (0.84% of the median control build of 202.09 s): kept under the rule above. Each candidate arm loaded `map_id_range_up` in the verified tier and published and restored its one entry (publication and restoration errors 0); all ten builds, launches and client runs return 0, and every integrity phase (before publication, published, mid-run, before and after withdrawal) returns 0. Pair 4's control ran under host load 17.03, which the median reads as one pair of five. With the libbpf cohort 1875 (median −16.950 s) this proposal is kept on two real builds; the Linux-subtree build (2010, about 1.1 s) did not keep it. Raw output: `raw/usecase-applications/20261127-coord-idmap-count1-linux-kernel-five-pairs/`.
