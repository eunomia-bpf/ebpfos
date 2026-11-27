# Case 2: kept proposal 1875 on the npm test workload (RQ7), plan written before the first pair

Coordinator, 2026-11-27. The kept proposal of cohort 1875 (idmap-single-id-count1, `map_id_range_up`) timed on the fourth real workload the reviewer list names: the existing `npm` workload of `experiments/perf/attribution/compilation.py` (the npm CLI 9.2.0 test suite under node 18.19.1, `--no-coverage --jobs=4`) from the workload disk `/workspaces/store/npm-test-workload-20261127/workload-data.ext4` (README.md there).

Command: the 1875 command unchanged except `--build-workload npm`, `--build-data-disk` the new disk, `--guest-memory-mib 4096` for both arms, and the run name. Five pairs.

Keep rule, stated now (operator rule 9b2312e512): keep when the median of the five candidate-minus-control paired workload wall times is below zero and the integrity and publication/restoration checks pass. The suite's own pass/fail counts (host check: 99 of 107 suites pass, the 7 failing ones need an editor, git or a terminal) are reported per arm beside the times; they gate nothing. Host load is reported beside each pair. One run.

## Job 2048 (run 20261127-coord-idmap-count1-npm-five-pairs): stopped by a named runner defect

All ten arms ran the suite to completion with identical results (107 of 107 suites: 105 passed, 1 failed, 1 skipped; 4,207 of 4,210 asserts passed; the failing suite is test/lib/commands/pack.js in every arm). The suite's status 1 ended the build-disk hold, which runs under `set -eu`, before its before-withdraw integrity phase, so that phase has no record in any arm, and the job reports failure. Times were recorded (median candidate-minus-control −8.998 s; pairs −9.00, +41.92, +123.85, −16.06, −13.34 s) and publication/restoration passed 1/1 in every candidate arm, but the keep rule needs every integrity check, so 2048 gives no verdict. Defect: the npm workload returns its test status as the build status. Fix: a completed run whose only nonzero status is failing tests returns 0 to the hold, the suite's result staying in validation_returncode (compilation.py). One rerun for this defect, same command and rule, run name ...-npm-five-pairs-r2.

## Job 2056 (run ...-npm-five-pairs-r2): the same defect, fixed only in part

The first fix returned 0 to `build-controller.rc`, but the hold also requires `/output/build.done` to be 0, which the workload still wrote as the suite status 1, so the before-withdraw phase again has no record in any arm (build-controller.rc 0, build.done 1, launch.rc 1). Times recorded: pairs −31.90, −100.36, +102.37, −55.74, −36.74 s, median −36.737 s; suites identical in every arm (105 of 107 pass, pack.js fails); publication/restoration 1/1 in every candidate arm. No verdict under the rule. Completed fix: build.done carries the same status as the return value. Rerun for the same named defect, run name ...-npm-five-pairs-r3.

## Result (job 2064, run 20261127-coord-idmap-count1-npm-five-pairs-r3): the cohort under the rule

| Pair | Control s | Candidate s | Candidate − control s | Host load1 max (control / candidate) |
|---|---|---|---|---|
| 0 | 240.807 | 305.415 | +64.608 | 11.89 / 13.89 |
| 1 | 102.781 | 248.148 | +145.367 | 5.05 / 10.88 |
| 2 | 118.377 | 109.037 | −9.341 | 8.18 / 7.73 |
| 3 | 102.118 | 121.277 | +19.159 | 4.81 / 7.73 |
| 4 | 340.838 | 281.118 | −59.720 | 14.55 / 11.92 |

Median paired difference +19.159 s: not kept under the rule above. With the defect fixed every check has its record: launch, build.done and controller status 0, every integrity phase (before publication, published, mid-run, before and after withdrawal) 0 in all ten arms, publication and restoration 1/1 with errors 0 in every candidate arm; the suite gives the same result in every arm (107 of 107 suites, 105 passed, test/lib/commands/pack.js failing; 4,207 of 4,210 asserts). The incomplete runs 2048 and 2056 (medians −8.998 s and −36.737 s) give no verdict and are not combined with this one. Proposal 1875 is kept on the libbpf, full Linux kernel and LLVM builds and not kept on the Linux-subtree build and the npm test suite.
