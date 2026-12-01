# kfifo-ir-capacity-variable-esize-specialized-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-variable-esize-specialized-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 1,658,880 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> An experiment-only finite branch split the already validated widths into
> separate `esize=1` and `esize=2` source-method calls. It preserves the
> valid-input behavior and uses ordinary LLVM lowering, but the stock
> verifier still rejected the resulting program at a map write:
> `R7 unbounded memory access` after 279 instructions in
> `results/kfifo-ir-capacity-variable-esize-specialized-20261002/`.
> Its BPF ELF grew from 263,088 to 265,448 bytes; neither run reached the
> complexity limit. Specializing the call alone did not supply a bound on
> the persistent ring offset in this compilation shape.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-variable-esize-specialized-20261002/sources.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migraterename-20261003
- `kfifo-ir-capacity-variable-esize-specialized-20261002/sources.txt`: x86_descriptor_result=/workspaces/repository/results/kfifo-binding-x86-v5-wide3-20261002
- `kfifo-ir-capacity-variable-esize-specialized-20261002/summary.txt`: KFIFO_VARIABLE_ESIZE_LOAD_REJECT errno=13
- `kfifo-ir-capacity-variable-esize-specialized-20261002/summary.txt`: qemu_status=1
- `kfifo-ir-capacity-variable-esize-specialized-20261002/summary.txt`: method_mode=specialized
- `kfifo-ir-capacity-variable-esize-specialized-20261002/console.log`: processed 279 insns (limit 1000000) max_states_per_insn 1 total_states 15 peak_states 15 mark_read 0
- `kfifo-ir-capacity-variable-esize-specialized-20261002/checked/binding-plan.json`: pointers[0].target_count=32
- `kfifo-ir-capacity-variable-esize-specialized-20261002/unbound/binding-plan.json`: pointers[0].target_count=32

The extract contains 87 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-variable-esize-specialized-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-variable-esize-specialized-20261002.tar.gz.key-001.csv).
