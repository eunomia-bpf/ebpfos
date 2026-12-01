# u-context-shape-20261006.tar.gz

Recorded 2026-10-10 from `results/u-context-shape-20261006.tar.gz`. Run date 2026-10-06 (name); workstream U; stored allocation 4,096 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md](../../archive/experiments/u-imports/EFFECT-BTF-RECONCILIATION.md):

> Tracing the same cut form past entry construction exposed a second mismatch:
> the entry pass clones the debug type nodes, so the inventory and declaration
> prototype nodes are structurally equal but no longer pointer-identical. The
> context pass now compares their BTF-named struct type, size and member layout
> before using the exact native address. After BTF type recovery, entry,
> publish, early section and machine passes, `___task_rq_lock` changes from
> zero to two wrapper calls. Changing the image address still leaves both native
> calls intact. Host LLVM evidence is in
> `results/u-context-shape-20261006.tar.gz`; the full same-image candidate was
> restarted with this final pass and its guest count remains pending.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-context-shape-20261006/post_entry_before.symbols.txt`: U bpf_ebpfos_component_pointer_result
- `u-context-shape-20261006/post_entry_shape.symbols.txt`: U bpf_ebpfos_component_pointer_result
- `u-context-shape-20261006/wrong_address.symbols.txt`: U bpf_ebpfos_component_pointer_result

The extract contains 9 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 4 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-context-shape-20261006.tar.gz.001.csv](u-context-shape-20261006.tar.gz.001.csv).
