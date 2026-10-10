# docs-cleanup-futex-word-migration-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-futex-word-migration-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/futex-word-migration/README.md](../../../experiments/proto/futex-word-migration/README.md):

> Compressed raw logs/commands/analysis. Record 12 parsing removes only the exact intervening input-device notice; raw console unchanged. Image read in place; temporary executable/initramfs removed; no whole-image batch. Full report/reproduction/next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: success. Retention, failed comparison and rollback update/wake the original and
- `original-report.md`: Forward requeue calls took 1.07–2.33 us; failed comparison 0.93–1.24 us;
- `original-report.md`: with `FUTEX_WAIT_PRIVATE` on the original word, with a one-second timeout.
- `original-report.md`: **Result:** all 40 cases passed their stated controls. The reference sees 8
- `current-report.md`: Copy-only publishes 8 at the replacement but leaves the task asleep 10.14–10.18 ms. Repair wakes the old key without changing its value. Requeue makes replacement progress wake the task, yet its saved original pointer still reads 7. Wait success is not predicate success. Reference always reads 8; retention/failure/rollback match it. All 80 wait calls return 0 without timeout; tasks join, later wakes find zero, live waiter count returns to zero.
- `current-report.md`: Observed microseconds: forward requeue 1.07–2.33; failed comparison 0.93–1.24; reverse 0.50–0.70; copy/requeue plus proc observation 14.13–18.62; rollback 14.66–15.44. Wake-to-completion: retained/requeued/abort/rollback 29.29–94.71, reference 31.71–83.98, repair 46.31–242.45. Includes clock/syscall/scheduling; no latency bounds.
- `current-report.md`: | Rule | Functions newly admitted | Differential test |

The extract contains 22 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-futex-word-migration-20261010.tar.gz.001.csv](docs-cleanup-futex-word-migration-20261010.tar.gz.001.csv).
