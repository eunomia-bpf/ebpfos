# p-root-pointer-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/p-root-pointer-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/pointer-graph.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/pointer-graph.md):

> `pointer_graph.cpp` reads saved LLVM 18.1.3 IR and follows uses from a
> selected pointer argument. It reports constant-offset GEPs and pointer loads
> without changing IR or BPF bytecode. Raw direct-path output and the
> invalid-argument diagnostic are under `results/p-root-pointer-20261002/`;
> the follow-up merge-path output is under `results/p-root-merge-20261002/`.

From [docs/lessons/synthetic-entry-memory.md](../../../docs/lessons/synthetic-entry-memory.md):

> The 2026-10-02 pointer graph found `hrtimer_active`'s first load inside an 80-byte map object, but its loaded pointer was still a verifier scalar and the next dereference rejected. The entry-root diagnostic explicitly limits its bounded map roots: they do not establish Linux object identity, aliases, lifetime, synchronization or state equality. Raw: `results/p-root-pointer-20261002/` and `results/p-root-merge-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `p-root-pointer-20261002/xfrm-root.tsv`: counts.status.nested_root_needs_binding=1
- `p-root-pointer-20261002/xfrm-root.tsv`: counts.status.merged_pointer_unresolved=2
- `p-root-pointer-20261002/xfrm-root.tsv`: outcomes[0].status=nested_root_needs_binding
- `p-root-pointer-20261002/xfrm-root.tsv`: outcomes[1].status=merged_pointer_unresolved
- `p-root-pointer-20261002/xfrm-root.tsv`: outcomes[2].status=merged_pointer_unresolved
- `p-root-pointer-20261002/xfrm-root.tsv`: numeric.offset_bytes.count=3
- `p-root-pointer-20261002/xfrm-count.tsv`: outcomes[1].status=direct_access
- `p-root-pointer-20261002/xfrm-count.tsv`: outcomes[2].status=direct_access
- `p-root-pointer-20261002/xfrm-count.tsv`: numeric.offset_bytes.count=3
- `p-root-pointer-20261002/xfrm-count.tsv`: small_rows[0].status=direct_access
- `p-root-pointer-20261002/xfrm-count.tsv`: small_rows[1].status=direct_access
- `p-root-pointer-20261002/xfrm-count.tsv`: small_rows[2].status=direct_access

The extract contains 186 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Selected logs up to 2 MB were read in full; the CSV line column identifies their source lines. They preserve key observations rather than large raw logs.

CSV extracts: [p-root-pointer-20261002.tar.gz.key-001.csv](p-root-pointer-20261002.tar.gz.key-001.csv).
