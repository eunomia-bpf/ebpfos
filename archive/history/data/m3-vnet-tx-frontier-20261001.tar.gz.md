# m3-vnet-tx-frontier-20261001.tar.gz

Recorded 2026-10-10 from `results/m3-vnet-tx-frontier-20261001.tar.gz`. Run date 2026-10-01 (name); workstream M3; stored allocation 552,960 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-tx-lowering-summary.md](../../../docs/history/toolchain-before-end-state/retired-takeover/experiments/modules/restricted/virtio-net-tx-lowering-summary.md):

> With the rule, the source closure reports `changed=1 unmapped=0`; LLVM IR
> shows the volatile load/store and `llc -march=bpf` emits an ELF object.
> Raw original and revised lowering, plugin build, IR and codegen:
> `results/m3-vnet-tx-frontier-20261001/`. This is a compiler check only;
> the non-sleepable import filter, stock-verifier load, live TX takeover,
> fault fallback and native return remain untested for this callback.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m3-vnet-tx-frontier-20261001.tar.gz:artifact-counts`: regular_files=6
- `m3-vnet-tx-frontier-20261001.tar.gz:artifact-counts`: member_bytes=1573273
- `m3-vnet-tx-frontier-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1
- `m3-vnet-tx-frontier-20261001.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=1

The extract contains 8 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-vnet-tx-frontier-20261001.tar.gz.001.csv](m3-vnet-tx-frontier-20261001.tar.gz.001.csv).
