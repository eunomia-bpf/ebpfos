# docs-cleanup-futex-signal-restart-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-futex-signal-restart-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/archive/process-versions/futex-signal-restart/README.md](../../../experiments/proto/archive/process-versions/futex-signal-restart/README.md):

> Compressed raw includes logs/identity/commands/analysis. Image read in place; temporary executable/initramfs removed; no full batch. Full report/reproduction/next question. Preservation audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-report.md`: deadline, or return to the original address and timeout arguments?
- `original-report.md`: all 7, and result records. Two child processes use shared, non-PI futexes:
- `original-report.md`: **Result:** all 32 cases passed their stated controls.
- `references.txt`: docs/lessons/futex-relative-timeout-replay.md:7:On 2026-10-10 [bf6c82f2](https://github.com/eunomia-bpf/ebpfos/commit/bf6c82f2) interrupted native shared-futex waits about 80 ms into an original 200 ms timeout. Eight explicit old-address/full-duration retries finished at 280.40–280.71 ms, 80.20–80.49 ms later than their independent reference duration. Eight replacement-address retries using the original monotonic deadline finished at 200.13–200.40 ms. Kernel stop/continue also retained the original duration while restoring the old address. Evidence: [signal-restart report](../../../experiments/proto/archive/process-versions/futex-signal-restart/README.md), `re
- `docs-cleanup-futex-signal-restart-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-futex-signal-restart-20261010.tar.gz:artifact-counts`: member_bytes=9590

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-futex-signal-restart-20261010.tar.gz.001.csv](docs-cleanup-futex-signal-restart-20261010.tar.gz.001.csv).
