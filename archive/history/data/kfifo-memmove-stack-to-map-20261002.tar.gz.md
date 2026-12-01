# kfifo-memmove-stack-to-map-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-memmove-stack-to-map-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 421,888 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md](../../../docs/history/toolchain-before-end-state/kfifo-postcodegen/COPY-LOWERING.md):

> The same script accepts `stack` as a third argument. This puts the source
> bytes in a 32-byte BPF stack array and keeps the destination in the map
> value. The C entry still calls `__builtin_memmove`, but LLVM 19 proves the
> two objects disjoint and emits dynamic `llvm.memcpy`; the existing generic
> memcpy lowering handles it. In
> `results/kfifo-memmove-stack-to-map-20261002/`, all 4,352 offset and length
> cases passed in the same KVM image, with the complete destination map value
> compared after each call. This is one concrete case where ordinary alias
> analysis selects a simpler copy primitive without a handwritten
> subsystem rule.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-memmove-stack-to-map-20261002/summary.txt`: Booting from ROM...
- `kfifo-memmove-stack-to-map-20261002/summary.txt`: MEMMOVE_OVERLAP_EXEC_PASS cases=4352
- `kfifo-memmove-stack-to-map-20261002/summary.txt`: qemu_status=1
- `kfifo-memmove-stack-to-map-20261002/summary.txt`: source_mode=stack
- `kfifo-memmove-stack-to-map-20261002/console.log`: MEMMOVE_OVERLAP_EXEC_PASS cases=4352

The extract contains 15 observation/field/table rows from 0 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 16 regular files and read 5 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-memmove-stack-to-map-20261002.tar.gz.key-001.csv](kfifo-memmove-stack-to-map-20261002.tar.gz.key-001.csv).
