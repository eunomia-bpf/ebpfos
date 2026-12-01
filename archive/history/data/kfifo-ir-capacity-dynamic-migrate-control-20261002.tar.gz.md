# kfifo-ir-capacity-dynamic-migrate-control-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-dynamic-migrate-control-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 389,120 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> The same generated BPF object was then exercised through fresh maps and
> program loads. For each 16- and 32-byte capacity, the guest filled the
> queue, read some elements, wrote new elements across the ring boundary,
> and left a full logical queue pending. A DWARF-generated field-copy plan
> moved the pointer-free map value to a fresh map; after the old program
> closed, the new load drained every pending two-byte element in order.
> `results/kfifo-ir-capacity-dynamic-migrate-control-20261002/` records
> three loads, two sequential migrations, 68 calls and 38 map lookups in
> four-vCPU KVM. The plan is same-layout and copies all eight fields; the
> ephemeral pointer is reconstructed on each call. This tests quiesced
> state continuity, not a live concurrent cutover or layout conversion.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-dynamic-migrate-control-20261002/sources.txt`: source_result=/workspaces/repository/results/kfifo-ir-capacity-dynamic-full-wrap-20261002
- `kfifo-ir-capacity-dynamic-migrate-control-20261002/summary.txt`: Booting from ROM...
- `kfifo-ir-capacity-dynamic-migrate-control-20261002/summary.txt`: KFIFO_DYNAMIC_MIGRATE_EXEC_PASS loads=3 migrations=2 calls=68 map_checks=38 sizes=2
- `kfifo-ir-capacity-dynamic-migrate-control-20261002/summary.txt`: qemu_status=1
- `kfifo-ir-capacity-dynamic-migrate-control-20261002/summary.txt`: mapping_mode=correct
- `kfifo-ir-capacity-dynamic-migrate-control-20261002/console.log`: KFIFO_DYNAMIC_MIGRATE_EXEC_PASS loads=3 migrations=2 calls=68 map_checks=38 sizes=2

The extract contains 69 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-dynamic-migrate-control-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-dynamic-migrate-control-20261002.tar.gz.key-001.csv).
