# kfifo-ir-capacity-dynamic-kvm-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-dynamic-kvm-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 749,568 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> The dynamic fixture also ran in four-vCPU KVM at
> `results/kfifo-ir-capacity-dynamic-kvm-20261002/`. The wrapper linked the
> unchanged-C-derived `__kfifo_init` method after the recorded bit-scan
> lowering. The stock verifier admitted it. Calls with 16 and 32 byte
> requests returned masks 7 and 15 for two-byte elements, and two direct
> map lookups checked those masks, zero counters and element size. The
> bounded LLVM upper bound (32 bytes) passed the DWARF array check before
> code generation. The wrapper writes scalar state by hand; the generated
> binding header is diagnostic here and is not used by the executing BPF
> program. This demonstrates dynamic initializer execution with a map-backed
> buffer, not automatic stateful takeover.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-dynamic-kvm-20261002/sources.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migraterename-20261003
- `kfifo-ir-capacity-dynamic-kvm-20261002/sources.txt`: x86_descriptor_result=/workspaces/repository/results/kfifo-binding-x86-v5-wide3-20261002
- `kfifo-ir-capacity-dynamic-kvm-20261002/summary.txt`: KFIFO_DYNAMIC_EXEC_PASS sizes=2 calls=2 map_checks=2
- `kfifo-ir-capacity-dynamic-kvm-20261002/summary.txt`: qemu_status=1
- `kfifo-ir-capacity-dynamic-kvm-20261002/console.log`: KFIFO_DYNAMIC_EXEC_PASS sizes=2 calls=2 map_checks=2
- `kfifo-ir-capacity-dynamic-kvm-20261002/checked/binding-plan.json`: pointers[0].target_count=32
- `kfifo-ir-capacity-dynamic-kvm-20261002/unbound/binding-plan.json`: pointers[0].target_count=32

The extract contains 81 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 26 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-dynamic-kvm-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-dynamic-kvm-20261002.tar.gz.key-001.csv).
