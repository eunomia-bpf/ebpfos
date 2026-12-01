# kfifo-binding-x86-v3-capacity-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-binding-x86-v3-capacity-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 1,695,744 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md):

> The ninth argument `checked` supplies the explicit relation
> `--capacity data=16` to the experimental generator. Its plan records the
> required capacity and DWARF array length. The 16-byte target passed the
> same eight-call KVM sequence in
> `results/kfifo-binding-x86-v3-capacity-20261002/`. Applying that relation
> to the saved 8-byte target was rejected before code generation with
> `required 16 bytes, found 8` in
> `results/kfifo-binding-x86-v4-short-20261002/capacity-reject.log`.
> This check proves only that the declared static array is long enough for
> the supplied capacity; the capacity assertion itself still comes from
> outside DWARF and must agree with the actual FIFO configuration.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-binding-x86-v3-capacity-20261002/binding-plan.json`: pointers[0].target_count=16
- `kfifo-binding-x86-v3-capacity-20261002/summary.txt`: Booting from ROM...
- `kfifo-binding-x86-v3-capacity-20261002/summary.txt`: KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=8 map_checks=6
- `kfifo-binding-x86-v3-capacity-20261002/summary.txt`: qemu_status=1
- `kfifo-binding-x86-v3-capacity-20261002/summary.txt`: binding_target=data
- `kfifo-binding-x86-v3-capacity-20261002/summary.txt`: descriptor_source=x86
- `kfifo-binding-x86-v3-capacity-20261002/summary.txt`: instance_mode=single
- `kfifo-binding-x86-v3-capacity-20261002/summary.txt`: capacity_mode=checked
- `kfifo-binding-x86-v3-capacity-20261002/current-layout-summary.txt`: descriptor_size=24 state_size=68 scalars=4 pointers=1
- `kfifo-binding-x86-v3-capacity-20261002/console.log`: KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=8 map_checks=6
- `kfifo-binding-x86-v3-capacity-20261002/current-layout/binding-plan.json`: pointers[0].target_count=16
- `kfifo-binding-x86-v3-capacity-20261002/source-methods.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migraterename-20261003

The extract contains 91 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 29 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-binding-x86-v3-capacity-20261002.tar.gz.key-001.csv](kfifo-binding-x86-v3-capacity-20261002.tar.gz.key-001.csv).
