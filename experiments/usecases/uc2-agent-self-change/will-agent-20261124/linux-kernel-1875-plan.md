# Case 2: kept proposal 1875 on a full Linux kernel build (RQ7), plan written before the first pair

Coordinator, 2026-11-27. The kept proposal of cohort 1875 (idmap-single-id-count1, `map_id_range_up`) timed on a full kernel build: the new `linux-kernel` workload of `experiments/perf/attribution/compilation.py` builds the official linux-7.1.8 release with `make tinyconfig` and then `make -j4 vmlinux` inside the guest root, from the workload disk `/workspaces/store/linux-build-workload-20261127/workload-data.ext4` (README.md there: unchanged compilation root, six official Ubuntu tool packages, kernel.org tarball; no copy of the repository kernel). The Linux-subtree run (2010, tools/lib/api, about 1.1 s per build) was too short to stand for a kernel build.

Command: the 1875 command unchanged except `--build-workload linux-kernel`, `--build-data-disk` the new disk, and the run name. Five pairs.

Keep rule, stated now (operator rule 9b2312e512): keep when the median of the five candidate-minus-control paired build times is below zero and the integrity and publication/restoration checks pass. Host load is reported beside each pair; nothing else gates the result. One run.
