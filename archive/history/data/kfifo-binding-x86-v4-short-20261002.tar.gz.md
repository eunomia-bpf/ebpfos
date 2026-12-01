# kfifo-binding-x86-v4-short-20261002.tar.gz

Extract review, 2026-10-10: numbered verifier instructions/register states and IR dump lines were removed from the committed key-data extract. Verdicts, named counts/timings, failure reasons and recorded tool/input observations remain. This review used the saved CSV; it does not claim a fresh read of removed raw data.

Recorded 2026-10-10 from `results/kfifo-binding-x86-v4-short-20261002.tar.gz`. Run date 2026-10-02 (name); workstream KFIFO; stored allocation 1,699,840 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md](../../../docs/history/toolchain-before-end-state/kfifo-lifecycle/DESCRIPTOR-BINDING.md):

> The `v4` layout has only `data[8]` followed immediately by `guard[8]`,
> while initialization still advertises a 16-byte FIFO. The generator's
> current pointer check accepts any nonempty byte array. In
> `results/kfifo-binding-x86-v4-short-20261002/`, the generated program
> loaded through the stock verifier; after nine one-byte writes, the guest
> found `guard[0]=3`. The write stayed within the map value but crossed the
> field boundary. The original 16-byte layout passed again in
> `results/kfifo-binding-x86-v3-postshort-20261002/`. A complete binding
> algorithm therefore needs an explicit capacity relation between the FIFO
> descriptor and its target byte array; DWARF layout and verifier acceptance
> alone do not establish that relation.

From [docs/lessons/array-member-bounds-versus-allocation.md](../../../docs/lessons/array-member-bounds-versus-allocation.md):

> An earlier concrete control appears in the 2026-10-02 kfifo binding record. A descriptor advertised 16 bytes while its map member held eight followed by a guard. The stock-loaded one-byte writer reached the guard on its ninth write. A two-byte-element variant similarly crossed `data[16]` when the descriptor required 32 bytes. Both accesses remained inside the map allocation. An explicit accurate byte-capacity relation rejected the short target; layout information alone did not infer that relation. Raw: `results/kfifo-binding-x86-v4-short-20261002/`, `results/kfifo-binding-x86-v6-wide-short-20261002/`. This was hand-specified experimental binding, not automatic source ownership. The same member-versus-allocation distinction later affected callback analysis.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `kfifo-binding-x86-v4-short-20261002/summary.txt`: KFIFO_PERSISTENT_STATE_MISMATCH slot=0 expected_in=9 actual_in=9 expected_out=0 actual_out=0 actual_mask=15 actual_esize=1 actual_generation=2 actual_guard=3 expected_byte=3 actual_byte=3
- `kfifo-binding-x86-v4-short-20261002/summary.txt`: Booting from ROM...
- `kfifo-binding-x86-v4-short-20261002/summary.txt`: qemu_status=3
- `kfifo-binding-x86-v4-short-20261002/summary.txt`: binding_target=data
- `kfifo-binding-x86-v4-short-20261002/summary.txt`: descriptor_source=x86
- `kfifo-binding-x86-v4-short-20261002/summary.txt`: state_layout=v4
- `kfifo-binding-x86-v4-short-20261002/summary.txt`: scalar_binding_mode=correct
- `kfifo-binding-x86-v4-short-20261002/summary.txt`: instance_mode=single
- `kfifo-binding-x86-v4-short-20261002/current-layout-summary.txt`: descriptor_size=24 state_size=68 scalars=4 pointers=1
- `kfifo-binding-x86-v4-short-20261002/source-methods.txt`: source_method_result=/workspaces/repository/results/kfifo-lifecycle-persistent16migraterename-20261003

The extract contains 91 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 32 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Log extracts use bounded head/tail previews; the CSV coordinates refer to those previews. They preserve key observations rather than large raw logs.

CSV extracts: [kfifo-binding-x86-v4-short-20261002.tar.gz.key-001.csv](kfifo-binding-x86-v4-short-20261002.tar.gz.key-001.csv).
