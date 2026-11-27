# Case 2: kept proposal 1875 on an LLVM build (RQ7), plan written before the first pair

Coordinator, 2026-11-27. The kept proposal of cohort 1875 (idmap-single-id-count1, `map_id_range_up`) timed on the third real build the reviewer list names: the existing `llvm` workload of `experiments/perf/attribution/compilation.py` (CMake/Ninja configure of LLVM 23.1.6, Release, then the LLVMCore target with four jobs) from the workload disk `/workspaces/store/llvm-build-workload-20261127/workload-data.ext4` (README.md there: unchanged compilation root, 39 official Ubuntu packages, the official llvm-project 23.1.6 release; host check LLVMCore rc 0).

Command: the 1875 command unchanged except `--build-workload llvm`, `--build-data-disk` the new disk, `--guest-memory-mib 6144` for both arms (the C++ build needs more than the 2048 MiB of the C builds), and the run name. Five pairs.

Keep rule, stated now (operator rule 9b2312e512): keep when the median of the five candidate-minus-control paired build times (configure plus LLVMCore, the workload's wall time) is below zero and the integrity and publication/restoration checks pass. Host load is reported beside each pair; nothing else gates the result. One run.

## Result (job 2026, run 20261127-coord-idmap-count1-llvm-five-pairs)

| Pair | Control build s | Candidate build s | Candidate − control s | Host load1 max (control / candidate) |
|---|---|---|---|---|
| 0 | 834.221951 | 606.726760 | −227.495191 | 17.37 / 18.50 |
| 1 | 853.822951 | 812.496277 | −41.326675 | 14.04 / 13.33 |
| 2 | 881.083266 | 945.614273 | +64.531007 | 19.55 / 17.81 |
| 3 | 461.742267 | 834.494827 | +372.752560 | 7.45 / 15.20 |
| 4 | 521.175666 | 480.227886 | −40.947779 | 9.28 / 7.31 |

Median paired difference −40.947779 s (4.9% of the median control build of 834.22 s): kept under the rule above. Each candidate arm loaded `map_id_range_up` in the verified tier and published and restored its one entry (publication and restoration errors 0); all ten configure-plus-LLVMCore builds, launches and client runs return 0, and every integrity phase (before publication, published, mid-run, before and after withdrawal) returns 0. The host was shared with the PostgreSQL mballoc cohort and the Redis admission jobs (load1 max 7.3 to 19.6), so single pairs swing by hundreds of seconds; the median rule reads each as one of five. With the libbpf (−16.950 s) and full Linux kernel (−1.573 s) cohorts, proposal 1875 is kept on three real builds; the Linux-subtree build (2010, about 1.1 s) did not keep it. Raw output: `raw/usecase-applications/20261127-coord-idmap-count1-llvm-five-pairs/`.
