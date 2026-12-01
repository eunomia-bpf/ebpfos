# u-pointer-publication-20261015

Recorded 2026-10-10 from `results/u-pointer-publication-20261015`. Run date 2026-10-15 (name); workstream U. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/u-imports/pointer-publication-20261015/analysis.md](../../archive/experiments/u-imports/pointer-publication-20261015/analysis.md):

> Raw evidence remains compressed in `results/u-pointer-publication-20261015/`:
> both compiler arms, actual source units and controls, the counterexample,
> matching binaries,38 normal receipts, six final caller receipts and the
> separate preliminary failures, all guest commands/serial streams and complete
> source/derived archives. After source/evidence commit **6da2a1346** was pushed,
> all38 archived ELF and writer hashes and five source-file hashes matched the
> verified build. Its remaining **69,843,964 bytes** were deleted; the earlier
> **58,240,064 bytes** of guest build copies had already been removed after their
> five complete serial logs were checked. Raw evidence remains; see
> retirement and `cleanup.json.gz`. Annotations+0, cumulative1. No kernel change,
> new KOperation, raised limit, whole-image batch or target execution.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-pointer-publication-20261015/scope-18278-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EINVAL
- `u-pointer-publication-20261015/scope-18278-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EINVAL
- `u-pointer-publication-20261015/scope-18278-before.load.log.gz`: libbpf: failed to load object '/18278-before.o'
- `u-pointer-publication-20261015/scope-2718-before.load.log.gz`: libbpf: prog '__wk_load_test': BPF program load failed: -EACCES
- `u-pointer-publication-20261015/scope-2718-before.load.log.gz`: libbpf: prog '__wk_load_test': failed to load: -EACCES
- `u-pointer-publication-20261015/scope-2718-before.load.log.gz`: libbpf: failed to load object '/2718-before.o'

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 410 regular files and read 106 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [u-pointer-publication-20261015.001.csv](u-pointer-publication-20261015.001.csv).
