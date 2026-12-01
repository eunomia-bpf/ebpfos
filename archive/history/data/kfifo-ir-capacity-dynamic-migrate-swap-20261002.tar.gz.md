# kfifo-ir-capacity-dynamic-migrate-swap-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-dynamic-migrate-swap-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 389,120 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> An explicit but wrong `produced↔consumed` migration mapping has the same
> field shapes. It generated a plan and reached the new program, but its
> first pending read returned `-3` instead of one element in
> `results/kfifo-ir-capacity-dynamic-migrate-swap-20261002/`. The correct
> plan passed again after this negative control. The field relation still
> needs a semantic oracle; layout compatibility alone cannot certify it.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-dynamic-migrate-swap-20261002/summary.txt`: KFIFO_DYNAMIC_MIGRATE_RETURN_MISMATCH size=16 op=2 expected=1 actual=4294967293
- `kfifo-ir-capacity-dynamic-migrate-swap-20261002/sources.txt`: source_result=/workspaces/repository/results/kfifo-ir-capacity-dynamic-full-wrap-20261002
- `kfifo-ir-capacity-dynamic-migrate-swap-20261002/summary.txt`: qemu_status=3
- `kfifo-ir-capacity-dynamic-migrate-swap-20261002/summary.txt`: mapping_mode=swap

The extract contains 61 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 12 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-dynamic-migrate-swap-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-dynamic-migrate-swap-20261002.tar.gz.key-001.csv).
