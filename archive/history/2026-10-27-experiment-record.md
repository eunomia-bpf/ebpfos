# Experiment source cleanup (2026-10-27)

ORGD removed 124 one-off source files (764,437 bytes) from 50 completed studies. The [removal CSV](2026-10-27-experiment-removals.csv) records every path, its analysis, the source commit and Git blob, the study's newest file time and its idle interval. This continues the [October 24 cleanup](2026-10-24-experiment-record.md). The [ORGD summary CSV](2026-10-27-ORGD.csv) covers the acceptance table, lesson merge and this cleanup.

A study qualified only when it was outside `archive/experiments/proto`, had an analysis, had no file touched within twelve hours, had unchanged committed source, and had no external static source/configuration reference found by the scan. The scan included study directory names, unambiguous file/module names, Make/CMake files, other source languages, configuration files and current product/test sources. References inside the same retired study do not make a shared dependency. Recently changed studies and studies with external consumers remain. The final age check skipped `archive/experiments/rt-live/system-query-source-batches-20261022` after its analysis link update; the youngest removed study was idle for 61.629 hours. This is a static reference check, not a general proof about dynamic path construction.

| Family | Files removed |
|---|---:|
| `eval` | 2 |
| `p-asm-files` | 26 |
| `rt-linking` | 6 |
| `rt-live` | 62 |
| `u-imports` | 23 |
| `v-verifier` | 5 |

All 202 retained study files were checked against the before-removal snapshot. The 107 CSVs and all configuration bytes are unchanged. One analysis's source link now points at the exact pre-cleanup Git file; its remaining text is unchanged. No raw results, prepared inputs, config, patch, CSV or analysis was deleted. The sources remain recoverable from the commit/blob named in each CSV row, for example `git show <source_commit>:<path>`; restore to an owned scratch location when inspecting an old runner rather than overwriting current work.

The existing host controls `test_hub_sources`, `test_owned_rows` and `test_compile_results` passed before removal (64 tests, 2.784 seconds) and after removal (64 tests, 1.757 seconds), using `TMPDIR=/var/tmp PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/workspaces/repository/tools/eval/whole_image python3 -m unittest test_hub_sources test_owned_rows test_compile_results`. These test committed source capture, preservation of concurrent Git edits, and compiler-result reporting. They are host diagnostics, not target execution. No shared compiler/runtime code or test was changed by this cleanup; no compiler census or KVM guest was run. Every removed Git blob and every retained record was checked, and whitespace checks pass.

Publication required integrating committed upstream document changes because `git pull --rebase` rejects the shared checkout's unrelated unstaged edits. The integration commits preserve those edits, including the pre-existing instruction-document edit; no stash, reset, branch or worktree was used. The three content areas each have their own ORGD commit.
