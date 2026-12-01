# kfifo-ir-capacity-dynamic-lifecycle-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-dynamic-lifecycle-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 1,642,496 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> `results/kfifo-ir-capacity-dynamic-lifecycle-20261002/` extends the
> generated binding to the original `__kfifo_in` and `__kfifo_out` method
> closures. One persistent map value is initialized at 16 bytes, written
> and read, then reinitialized at 32 bytes and written and read again.
> The four-vCPU guest loaded the stock-verifier program and passed six
> cross-call operations with six direct map checks of masks, counters and
> two-byte data. The bound extracted from both the analysis and execution
> wrapper IR is 32 bytes. That six-call run is a small dynamic stateful
> lifecycle; it does not test full or wrapped queues, concurrent calls,
> live handoff or automatic discovery of the pointer and field meanings.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-dynamic-lifecycle-20261002/sources.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migraterename-20261003
- `kfifo-ir-capacity-dynamic-lifecycle-20261002/sources.txt`: x86_descriptor_result=/workspaces/repository/results/kfifo-binding-x86-v5-wide3-20261002
- `kfifo-ir-capacity-dynamic-lifecycle-20261002/summary.txt`: KFIFO_DYNAMIC_LIFECYCLE_EXEC_PASS methods=3 sizes=2 calls=6 map_checks=6
- `kfifo-ir-capacity-dynamic-lifecycle-20261002/summary.txt`: qemu_status=1
- `kfifo-ir-capacity-dynamic-lifecycle-20261002/console.log`: KFIFO_DYNAMIC_LIFECYCLE_EXEC_PASS methods=3 sizes=2 calls=6 map_checks=6
- `kfifo-ir-capacity-dynamic-lifecycle-20261002/checked/binding-plan.json`: pointers[0].target_count=32
- `kfifo-ir-capacity-dynamic-lifecycle-20261002/unbound/binding-plan.json`: pointers[0].target_count=32

The extract contains 90 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-dynamic-lifecycle-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-dynamic-lifecycle-20261002.tar.gz.key-001.csv).
