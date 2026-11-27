# Case 2: kept proposal 1875 on an LLVM build (RQ7), plan written before the first pair

Coordinator, 2026-11-27. The kept proposal of cohort 1875 (idmap-single-id-count1, `map_id_range_up`) timed on the third real build the reviewer list names: the existing `llvm` workload of `experiments/perf/attribution/compilation.py` (CMake/Ninja configure of LLVM 23.1.6, Release, then the LLVMCore target with four jobs) from the workload disk `/workspaces/store/llvm-build-workload-20261127/workload-data.ext4` (README.md there: unchanged compilation root, 39 official Ubuntu packages, the official llvm-project 23.1.6 release; host check LLVMCore rc 0).

Command: the 1875 command unchanged except `--build-workload llvm`, `--build-data-disk` the new disk, `--guest-memory-mib 6144` for both arms (the C++ build needs more than the 2048 MiB of the C builds), and the run name. Five pairs.

Keep rule, stated now (operator rule 9b2312e512): keep when the median of the five candidate-minus-control paired build times (configure plus LLVMCore, the workload's wall time) is below zero and the integrity and publication/restoration checks pass. Host load is reported beside each pair; nothing else gates the result. One run.
