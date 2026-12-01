# kfifo-binding-data-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-binding-data-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 1,626,112 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md):

> In `results/kfifo-binding-data-20261002/`, the generated `data→data`
> binding passed the stock verifier and executed eight calls with six direct
> map checks in four-vCPU KVM. The same source methods handled state across
> calls and unsigned counter wraparound. In
> `results/kfifo-binding-source-20261002/`, the deliberately wrong
> `data→source` binding also loaded but the first write left the real FIFO
> data byte at zero; the oracle expected three and stopped the sequence.
> The missing-binding rejection is recorded in
> `results/kfifo-binding-missing-20261002.log`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-binding-data-20261002/summary.txt`: Booting from ROM...
- `kfifo-binding-data-20261002/summary.txt`: KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=8 map_checks=6
- `kfifo-binding-data-20261002/summary.txt`: qemu_status=1
- `kfifo-binding-data-20261002/summary.txt`: binding_target=data
- `kfifo-binding-data-20261002/current-layout-summary.txt`: descriptor_size=24 state_size=64 scalars=4 pointers=1
- `kfifo-binding-data-20261002/console.log`: KFIFO_PERSISTENT_EXEC_PASS methods=3 calls=8 map_checks=6
- `kfifo-binding-data-20261002/source-methods.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migratelayout-20261003

The extract contains 76 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 27 regular files and read 10 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-binding-data-20261002.tar.gz.key-001.csv](kfifo-binding-data-20261002.tar.gz.key-001.csv).
