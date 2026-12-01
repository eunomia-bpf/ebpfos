# m2-measurement-handoff-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-measurement-handoff-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 368,640 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The fresh matching-image build is underway at
> `results/r-unified-de109-20261005/`; the 177-root snapshot emits 117 objects.
> These are compiler outcomes, with no completed unified admission or BusyBox
> binding run yet. Measurement snapshot:
> `results/m2-measurement-handoff-20261005/fresh-build/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-measurement-handoff-20261005/build-checkpoint.tsv`: counts.reason.error: invalid operand in inline asm: 'shrl $$12,${0:k}=4
- `m2-measurement-handoff-20261005/build-checkpoint.tsv`: counts.reason.error: kernel-src/fs/dcache.c:1839:2: in function __d_alloc void (ptr, ptr, ptr): A call to built-in function 'memcpy' is not supported.=1
- `m2-measurement-handoff-20261005/build-checkpoint.tsv`: rows=177
- `m2-measurement-handoff-20261005/build-checkpoint.tsv`: counts.stage.built=117
- `m2-measurement-handoff-20261005/build-checkpoint.tsv`: counts.stage.codegen=48
- `m2-measurement-handoff-20261005/fresh-build/round.md`: Full classes and per-function outcomes: `results/m2-measurement-handoff-20261005/fresh-build/summary.json`, `results/m2-measurement-handoff-20261005/fresh-build/end-to-end.tsv`.
- `m2-measurement-handoff-20261005.tar.gz:artifact-counts`: regular_files=30
- `m2-measurement-handoff-20261005.tar.gz:artifact-counts`: member_bytes=1699697

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 30 regular files and read 30 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- m2-measurement-handoff-20261005/symbols/native-symbols.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-measurement-handoff-20261005.tar.gz.001.csv](m2-measurement-handoff-20261005.tar.gz.001.csv), [m2-measurement-handoff-20261005.tar.gz.002.csv](m2-measurement-handoff-20261005.tar.gz.002.csv).
