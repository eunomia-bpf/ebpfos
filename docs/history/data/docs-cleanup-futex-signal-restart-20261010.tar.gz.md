# docs-cleanup-futex-signal-restart-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-futex-signal-restart-20261010.tar.gz`. Run date 2026-10-10 (name); lane DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/futex-signal-restart/README.md](../../../experiments/proto/futex-signal-restart/README.md):

> Compressed raw includes logs/identity/commands/analysis. Image read in place; temporary executable/initramfs removed; no full batch. Full report/reproduction/next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: deadline, or return to the original address and timeout arguments?
- `original-report.md`: all 7, and result records. Two child processes use shared, non-PI futexes:
- `original-report.md`: **Result:** all 32 cases passed their stated controls.
- `current-report.md`: | Rule | Functions newly admitted | Differential test |
- `references.txt`: docs/lessons/futex-handled-signal-restart.md:7:In the 2026-10-10 [bf6c82f2 control](https://github.com/eunomia-bpf/ebpfos/commit/bf6c82f2), handled `SIGUSR1` with `SA_RESTART` returned `EINTR` in all 24 handled shared-futex cases. The eight without explicit retry finished at 80.30–80.46 ms and left no waiter. Explicit new-address/original-deadline retries continued to timeout near 200 ms, preserving those two fields but changing the handled-only API outcome. Evidence: [report](../../experiments/proto/futex-signal-restart/README.md), `results/px1-futex-signal-restart-20261010a/console.log.gz`, and its x86 signal-source analysis. All
- `references.txt`: docs/lessons/futex-relative-timeout-replay.md:7:On 2026-10-10 [bf6c82f2](https://github.com/eunomia-bpf/ebpfos/commit/bf6c82f2) interrupted native shared-futex waits about 80 ms into an original 200 ms timeout. Eight explicit old-address/full-duration retries finished at 280.40–280.71 ms, 80.20–80.49 ms later than their independent reference duration. Eight replacement-address retries using the original monotonic deadline finished at 200.13–200.40 ms. Kernel stop/continue also retained the original duration while restoring the old address. Evidence: [signal-restart report](../../experiments/proto/futex-signal-restart/README.md), `re

The extract contains 28 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [docs-cleanup-futex-signal-restart-20261010.tar.gz.001.csv](docs-cleanup-futex-signal-restart-20261010.tar.gz.001.csv).
