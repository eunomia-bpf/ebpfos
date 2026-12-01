# kfifo-ir-capacity-range-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-range-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 20,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> `results/kfifo-ir-capacity-range-20261002/` records LLVM 19.1.1 tool output,
> the two extracted JSON records, generated binding output, negative-control
> errors and hashes. Both wrappers yield 32 declared bytes, two-byte
> elements and map-value offset 20. Binding that extracted requirement to
> the 32-byte array succeeds; binding it to the 16-byte array fails before
> code generation with `required 32 bytes, found 16`. A deliberately wrong
> state offset 36 is rejected by IR pointer tracing.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-range-20261002/summary.txt`: IR_CAPACITY_PASS constant=32 dynamic_max=32 short=16 esize=2 wrong_offset=rejected unbounded=rejected
- `kfifo-ir-capacity-range-20261002/dynamic-binding/binding-plan.json`: pointers[0].target_count=32
- `kfifo-ir-capacity-range-20261002/full-binding/binding-plan.json`: pointers[0].target_count=32

The extract contains 87 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 19 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-range-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-range-20261002.tar.gz.key-001.csv).
