# m2-unified-btf-callback-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-btf-callback-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 5,378,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The BTF/callback round at compiler source `43b8d608` and paired loop-pass
> update `5d4bf5c6` find **0/82** deleted Python paths present; raw
> `results/m2-unified-btf-callback-20261005/{python-start,report/python,p-loops/report/python}/`.
> Both runs use committed orchestration, invoke C++ passes and reuse one IR
> work directory. Preparation copies complete committed C++ sources without
> parsing source/IR. The new indirect adapter invokes the C++ KOperation data
> pass and joins saved report tables; it was inspected, not invoked by M2.
> The typed-export/native-binding additions are C++; their Python files create
> test fixtures only. No removed generator was restored, copied or called,
> and no product Python reappearance was found in the inspected updates.

Recorded command/input/tool observations:

- `m2-unified-btf-callback-20261005/compiler-versions.txt`: Ubuntu clang version 18.1.3 (1ubuntu1)

Observed results (source statements, including failed attempts):

- `m2-unified-btf-callback-20261005/publish.log`: | codegen | register_constraint_output:{rsp} (4); <inline asm>:1:2: error: invalid register/token name (3) | 7 |
- `m2-unified-btf-callback-20261005/p-loops/publish.log`: | codegen | register_constraint_output:{rsp} (4); <inline asm>:1:2: error: invalid register/token name (3) | 7 |
- `m2-unified-btf-callback-20261005/config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `m2-unified-btf-callback-20261005/config.json`: pre_entry_steps[0].passes=ebpfos-btf-types,verify
- `m2-unified-btf-callback-20261005/config.json`: steps[0].passes=p-loop-iterators,p-loop-steps,verify
- `m2-unified-btf-callback-20261005/report/round.md`: | codegen | register_constraint_output:{rsp} (4); <inline asm>:1:2: error: invalid register/token name (3) | 7 |
- `m2-unified-btf-callback-20261005/report/round.md`: Full classes and per-function outcomes: `results/m2-unified-btf-callback-20261005/report/summary.json`, `results/m2-unified-btf-callback-20261005/report/end-to-end.tsv`.
- `m2-unified-btf-callback-20261005/python-start/restored.tsv`: rows=0

The extract contains 11,458 observation/field/table rows from 31 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,495 regular files and read 57 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-btf-callback-20261005.tar.gz.001.csv](m2-unified-btf-callback-20261005.tar.gz.001.csv), [m2-unified-btf-callback-20261005.tar.gz.002.csv](m2-unified-btf-callback-20261005.tar.gz.002.csv).
