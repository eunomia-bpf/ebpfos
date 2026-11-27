# Case 2: kept proposal 1875 on the npm test workload (RQ7), plan written before the first pair

Coordinator, 2026-11-27. The kept proposal of cohort 1875 (idmap-single-id-count1, `map_id_range_up`) timed on the fourth real workload the reviewer list names: the existing `npm` workload of `experiments/perf/attribution/compilation.py` (the npm CLI 9.2.0 test suite under node 18.19.1, `--no-coverage --jobs=4`) from the workload disk `/workspaces/store/npm-test-workload-20261127/workload-data.ext4` (README.md there).

Command: the 1875 command unchanged except `--build-workload npm`, `--build-data-disk` the new disk, `--guest-memory-mib 4096` for both arms, and the run name. Five pairs.

Keep rule, stated now (operator rule 9b2312e512): keep when the median of the five candidate-minus-control paired workload wall times is below zero and the integrity and publication/restoration checks pass. The suite's own pass/fail counts (host check: 99 of 107 suites pass, the 7 failing ones need an editor, git or a terminal) are reported per arm beside the times; they gate nothing. Host load is reported beside each pair. One run.
