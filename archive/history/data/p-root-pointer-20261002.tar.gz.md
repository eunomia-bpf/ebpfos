# p-root-pointer-20261002.tar.gz

Recorded 2026-10-10 from `results/p-root-pointer-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/pointer-graph.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/pointer-graph.md):

> `pointer_graph.cpp` reads saved LLVM 18.1.3 IR and follows uses from a
> selected pointer argument. It reports constant-offset GEPs and pointer loads
> without changing IR or BPF bytecode. Raw direct-path output and the
> invalid-argument diagnostic are under `results/p-root-pointer-20261002/`;
> the follow-up merge-path output is under `results/p-root-merge-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-root-pointer-20261002/xfrm-root.tsv`: rows=3
- `p-root-pointer-20261002/xfrm-root.tsv`: counts.status.nested_root_needs_binding=1
- `p-root-pointer-20261002/xfrm-root.tsv`: counts.status.merged_pointer_unresolved=2
- `p-root-pointer-20261002/xfrm-count.tsv`: numeric.offset_bytes.count=3
- `p-root-pointer-20261002.tar.gz:artifact-counts`: regular_files=6
- `p-root-pointer-20261002.tar.gz:artifact-counts`: member_bytes=34488

The extract contains 214 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-root-pointer-20261002.tar.gz.001.csv](p-root-pointer-20261002.tar.gz.001.csv).
