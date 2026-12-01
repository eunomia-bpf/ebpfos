# kfifo-ir-capacity-variable-esize-control-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-ir-capacity-variable-esize-control-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 1,650,688 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/IR-CAPACITY.md):

> The three-method variable-width object did reach KVM at
> `results/kfifo-ir-capacity-variable-esize-kvm-20261002/`, but the stock
> verifier rejected its first variable-width write into the map value:
> `R5 unbounded memory access` after 249 processed instructions. No method
> call executed. The BPF object, final IR, verifier log and source-derived
> method closure remain in that result directory. Static capacity bounds at
> the initializer call did not establish a verifier-visible bound for the
> later `in/out` copy offset. The same rejection was reproduced by the
> current harness at `results/kfifo-ir-capacity-variable-esize-control-20261002/`.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-ir-capacity-variable-esize-control-20261002/sources.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migraterename-20261003
- `kfifo-ir-capacity-variable-esize-control-20261002/sources.txt`: x86_descriptor_result=/workspaces/repository/results/kfifo-binding-x86-v5-wide3-20261002
- `kfifo-ir-capacity-variable-esize-control-20261002/summary.txt`: KFIFO_VARIABLE_ESIZE_LOAD_REJECT errno=13
- `kfifo-ir-capacity-variable-esize-control-20261002/summary.txt`: qemu_status=1
- `kfifo-ir-capacity-variable-esize-control-20261002/console.log`: processed 249 insns (limit 1000000) max_states_per_insn 1 total_states 11 peak_states 11 mark_read 0
- `kfifo-ir-capacity-variable-esize-control-20261002/checked/binding-plan.json`: pointers[0].target_count=32
- `kfifo-ir-capacity-variable-esize-control-20261002/unbound/binding-plan.json`: pointers[0].target_count=32

The extract contains 85 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-ir-capacity-variable-esize-control-20261002.tar.gz.key-001.csv](kfifo-ir-capacity-variable-esize-control-20261002.tar.gz.key-001.csv).
