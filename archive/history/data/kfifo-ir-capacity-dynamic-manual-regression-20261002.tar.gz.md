# kfifo-ir-capacity-dynamic-manual-regression-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-dynamic-manual-regression-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 749,568 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> `results/kfifo-ir-capacity-dynamic-generated-20261002/` runs the same
> two sizes with scalar writeback from the DWARF-generated binding header.
> The execution wrapper's IR is analyzed again after header insertion; its
> 32-byte upper bound matches the analysis wrapper. The source-derived
> initializer passed the stock verifier and both KVM map checks again.
> The manual control also passed at
> `results/kfifo-ir-capacity-dynamic-manual-regression-20261002/`.
> In that run the wrapper still selects `value->data` explicitly for
> initialization; it covers generated scalar writeback, not automatic pointer
> ownership or complete-object takeover.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-dynamic-manual-regression-20261002/sources.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migraterename-20261003
- `kfifo-ir-capacity-dynamic-manual-regression-20261002/sources.txt`: x86_descriptor_result=/workspaces/repository/results/kfifo-binding-x86-v5-wide3-20261002
- `kfifo-ir-capacity-dynamic-manual-regression-20261002/summary.txt`: Booting from ROM...
- `kfifo-ir-capacity-dynamic-manual-regression-20261002/summary.txt`: KFIFO_DYNAMIC_EXEC_PASS sizes=2 calls=2 map_checks=2
- `kfifo-ir-capacity-dynamic-manual-regression-20261002/summary.txt`: qemu_status=1
- `kfifo-ir-capacity-dynamic-manual-regression-20261002/summary.txt`: binding_mode=manual
- `kfifo-ir-capacity-dynamic-manual-regression-20261002/console.log`: KFIFO_DYNAMIC_EXEC_PASS sizes=2 calls=2 map_checks=2
- `kfifo-ir-capacity-dynamic-manual-regression-20261002/checked/binding-plan.json`: pointers[0].target_count=32
- `kfifo-ir-capacity-dynamic-manual-regression-20261002/unbound/binding-plan.json`: pointers[0].target_count=32

The extract contains 85 observation/field/table rows from 3 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 27 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-dynamic-manual-regression-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-dynamic-manual-regression-20261002.tar.gz.key-001.csv).
