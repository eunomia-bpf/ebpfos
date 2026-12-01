# kfifo-binding-x86-data-postv2-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-binding-x86-data-postv2-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 1,691,648 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md):

> The optional sixth argument selects the map state layout. With `v2`, a
> new leading field moves `state_value.data` from offset 16 to 20 while the
> original x86 `__kfifo.data` remains at offset 16. The generated plan in
> `results/kfifo-binding-x86-v2-data-20261002/` records that distinction.
> The v2 wrapper passed eight calls and six map checks in KVM. Binding the
> pointer to `source` instead failed the first byte check in
> `results/kfifo-binding-x86-v2-source-20261002/`; the v1 control passed
> again at `results/kfifo-binding-x86-data-postv2-20261002/`. This tests
> layout-independent source generation for these two simple state versions,
> with the pointer relationship still supplied explicitly.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-binding-x86-data-postv2-20261002/summary.txt`: Booting from ROM...
- `kfifo-binding-x86-data-postv2-20261002/summary.txt`: KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=8 map_checks=6
- `kfifo-binding-x86-data-postv2-20261002/summary.txt`: qemu_status=1
- `kfifo-binding-x86-data-postv2-20261002/summary.txt`: binding_target=data
- `kfifo-binding-x86-data-postv2-20261002/summary.txt`: descriptor_source=x86
- `kfifo-binding-x86-data-postv2-20261002/summary.txt`: state_layout=v1
- `kfifo-binding-x86-data-postv2-20261002/current-layout-summary.txt`: descriptor_size=24 state_size=64 scalars=4 pointers=1
- `kfifo-binding-x86-data-postv2-20261002/console.log`: KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=8 map_checks=6
- `kfifo-binding-x86-data-postv2-20261002/source-methods.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migratelayout-20261003

The extract contains 81 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 29 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-binding-x86-data-postv2-20261002.tar.gz.key-001.csv](kfifo-binding-x86-data-postv2-20261002.tar.gz.key-001.csv).
