# Retained evaluator table index

The [collection inputs](collection.config.json) enumerate 39 root CSV tables with 39 stored rows: one saved pointer row and 38 filesystem-retirement records. Current project status is indexed in [function status](../../docs/function-status.md).

## Saved evaluation pointer

[CURRENT.csv](CURRENT.csv) points to the archived [original analysis](../../archive/experiments/eval/native-zero-process-20261024/analysis.md) and [original results](../../archive/experiments/eval/native-zero-process-20261024/results.csv). The two path cells now name the existing records. The caption, the original `source_functions_running_in_place` value of 2 and the `execution_trust` field retain their source values. The trust field is `trusted native replacement: tty_termios_encode_baud_rate and read_zero`.

The referenced results contain 4,113 stored rows. Rows include preparation, guest, worker, version-choice and summary records. Repeated phases and the supplied-version choices retain their separate scopes; these record counts are not totals of independent experiments, calls or unique functions. The linked analysis retains the Native and livepatch timing intervals and the unresolved process-scoped effects.

| Original row kind | Stored rows |
|---|---:|
| `suite` | 2 |
| `build` | 3 |
| `upstream` | 3 |
| `preflight` | 3 |
| `canonical_function` | 2 |
| `effects` | 6 |
| `cause` | 48 |
| `runner` | 9 |
| `guest` | 18 |
| `job` | 912 |
| `worker` | 912 |
| `choice_case` | 1440 |
| `choice` | 9 |
| `switch` | 384 |
| `object_refusal` | 18 |
| `paired_cycle` | 192 |
| `summary` | 72 |
| `scope` | 18 |
| `source_preflight` | 6 |
| `source_unresolved` | 56 |

| Original backend cell | Stored rows |
|---|---:|
| Empty source cell | 174 |
| `native` | 2706 |
| `livepatch` | 1233 |

## Filesystem-retirement tables

Each of the 38 original cleanup tables contains one stored record. Their six column sets describe different output-retirement observations. File counts, logical bytes, allocated bytes, archive members and byte checks retain their original scope; they are not summed across these records. The complete input membership is in the collection file above.

| Source column set | Files / stored rows | Example original table |
|---|---:|---|
| `run, removed_build, regular_files, logical_bytes, allocated_bytes, unlinked_symlinks, guest_trees, component_files, tool_files, byte_checks, result_commit` | 25 | [balanced-cleanup.csv](balanced-cleanup.csv) |
| `build, files, logical_bytes, allocated_bytes, tools_archived, component_members_archived, remaining_build, published_analysis_commit` | 6 | [budget-cleanup.csv](budget-cleanup.csv) |
| `path, files_removed, logical_bytes_removed, allocated_bytes_removed, published_result_commit, retained_raw, retained_evaluator_archive_bytes` | 1 | [cleanup.csv](cleanup.csv) |
| `path, files_removed, logical_bytes_removed, allocated_bytes_removed, published_result_commit, retained_raw, retained_candidate` | 1 | [followup-cleanup.csv](followup-cleanup.csv) |
| `run, removed_build, files, logical_bytes, allocated_bytes, guest_trees, component_files, tool_files, byte_checks, result_commit` | 4 | [integration-cleanup.csv](integration-cleanup.csv) |
| `build, files, logical_bytes, allocated_bytes, tools_archived, component_members_archived, compiler_members_archived, remaining_build, published_analysis_commit` | 1 | [single-user-cleanup.csv](single-user-cleanup.csv) |

This index organizes the existing tables and repairs the saved pointer. It adds zero compilations, publications or guest executions.
