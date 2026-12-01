# docs-cleanup-overflow-lesson-index-20261010.tar.gz

Recorded 2026-10-10 from `results/docs-cleanup-overflow-lesson-index-20261010.tar.gz`. Run date 2026-10-10 (name); workstream DOCS; stored allocation 53,248 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/README.md](../../../docs/history/README.md):

> Index condensation audit.
>
> Overflow lesson-index merge audit.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `original-index.md`: - [Assembly spelling is not an instruction semantics](../../lessons/exact-text-assembly.md) — Exact-text rules gave tiny gains and failed to cover operand, flag and section behavior.
- `original-index.md`: - [DMTCP private state could not use the host-shared result filesystem](https://github.com/eunomia-bpf/ebpfos/blob/4505a83a/docs/lessons/dmtcp-shared-result-mapping.md) — MAP_SHARED failed before checkpoint when runtime backing files lived beside retained logs.
- `original-index.md`: - [Checked multiplication acquired a wide libcall after IR lowering](../../lessons/backend-overflow-libcalls.md) — Backend expansion of a narrow overflow intrinsic needed faithful two-result lowering before code generation.
- `original-index.md`: - [A sentinel-loop countdown overwrote the lookup result](../../lessons/sentinel-loop-result-clobber.md) — Stale byte layout and a shared result register broke a counted lookup.
- `references.txt`: docs/lessons/shared-document-rewrite-lost-entries.md:7:On 2026-10-10 this lessons workstream regenerated `docs/lessons.md` from a scratch catalog. [275a028c](https://github.com/eunomia-bpf/ebpfos/commit/275a028c) removed the four historical entries just added by [7d987697](https://github.com/eunomia-bpf/ebpfos/commit/7d987697): callback closure, substituted addresses, verified/executed program divergence and concurrent JIT retirement. The subsequent working-tree audit found those files unindexed, along with the unread-timer lesson. Concurrent arena/BTF additions also appeared twice. [a357a0b2](https://github.com/eunomia-bpf/ebpfos/commit/
- `docs-cleanup-overflow-lesson-index-20261010.tar.gz:artifact-counts`: regular_files=4
- `docs-cleanup-overflow-lesson-index-20261010.tar.gz:artifact-counts`: member_bytes=143980

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [docs-cleanup-overflow-lesson-index-20261010.tar.gz.001.csv](docs-cleanup-overflow-lesson-index-20261010.tar.gz.001.csv).
