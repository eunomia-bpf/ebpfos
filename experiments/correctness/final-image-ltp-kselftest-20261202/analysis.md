# Final-image LTP and kselftest

Question: what does each original LTP/kselftest item report on the frozen 04-isolation AOT image and its Native kernel?

Kernel gitlink: c6426300d83284b1a41d6fc039ca20944912e017. Configuration and observed image sizes/mtimes are in config.json. The existing correctness runners use 2,048 MiB and four vCPUs, with 60 seconds per LTP item and 40 seconds per kselftest item. Both comparison jobs use the kvm queue class. Each suite runs once on Native and once on AOT. No kernel, image, verifier or Native build is requested.

| Suite | Original list | Guest arms executed in this step |
| --- | ---: | ---: |
| LTP | 214 | 0 |
| kselftest | 125 | 0 |

The item files are extracted directly from the corresponding final-20261122/results.csv records cited in docs/evaluation/paper-numbers.md. Existing runners compare exit codes and their existing normalized verdict lines. LTP compares the multiset of verdict lines; kselftest compares its verdict list. The resulting per-item CSV also labels exit 0 as pass, LTP exit 32 / kselftest exit 4 as skip, other recorded exits as fail, and an absent exit as missing. Exit codes and raw verdicts remain available independently of these labels. These item labels do not count individual TAP/LTP subtests.

Input preparation observations: the first LTP host dry run reports FileNotFoundError for raw/ltp-20261113c/work-native/run-guest/fs/ltp. The first kselftest host dry run reports an absent raw/kselftest-20261111b/work-native/run-guest/fast-initramfs.gz, gzip return 1 and cpio premature end of archive. No guest started. SSH to um760 port 22 reports Connection timed out. Original item lists remain tracked. Job 3382 uses a separate 158-item LTP set; its images.json records the same AOT and Native image sizes/mtimes observed in config.json.

prepare.py uses the existing test-program builders and selects the original 214/125 names. It reuses their /var/tmp/core-ltp and /var/tmp/core-kst output paths, stores selected executable inputs under the shared tree's inputs/correctness/final-image-20261202, and records any missing names. The LTP source commit is in config.json. These are newly built test executables; identity with the unavailable earlier executables is not recorded. Host dry runs follow preparation; no guest is submitted until those finish.

Next: read the preparation job's worker.log, receipt.json, *-preparation.json and *-dry-run.json. Commit preparation observations, then submit run.py ltp and run.py kselftest with --kvm --task testsfinal. After completion, retain both jobs' ids, requests, receipts, execution commits, per-item CSVs, counts, differences and raw archive paths here, and commit/push the results. No full-suite execution has been recorded in this directory yet.

Preparation job 3423 / trial 1796219705321207561 returned 1. LTP built 214 and selected 214/214. Kselftest built 92 and selected 92/125, leaving 33 names in exec, memfd and timers. Its worker.log and per-suite preparation JSON retain the missing names. No guest ran. The next preparation command selects the kselftest build targets from the original item list and prepares only kselftest, retaining the LTP executables from 3423.

Preparation job 3425 / trial 1796220183233509120 returned 0 on preparation code c77068bbc8d522e4e2fd2648671db0c010e42a5f. Kselftest built and selected 125/125 with 0 missing. LTP selected inputs remain 214/214 from job 3423. Both host dry runs returned 0 with shell syntax rc 0, build=false and guest=false. preparation.json retains both jobs, their logs and receipts, selected-input counts, dry-run records, image observations and planned run commands. The next queued commands each run Native once and AOT once using the existing runners, 2,048 MiB and four vCPUs. Guest outcomes remain unrecorded at this step.
