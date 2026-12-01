# p-entry-root-20261002.tar.gz

Recorded 2026-10-10 from `results/p-entry-root-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 19,333,120 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/summary.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/summary.md):

> Raw object, build inputs, disassembly, initramfs, full guest log and QEMU exit
> code are under `results/p-entry-root-20261002/`. The entry-root pass is under
> `tools/componentizer/plan/entry_root/`. The fixed 139-candidate whole-tree
> count remains 35 BPF ELFs, zero admissions, zero takeovers; it was not rerun.
> Next generic step is a live typed root binding and source-loop proof, with
> remaining pointer arguments bound to their actual ownership contracts.

Recorded command/input/tool observations:

- `p-entry-root-20261002/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026

Observed results (source statements, including failed attempts):

- `p-entry-root-20261002/guest.log`: libbpf: prog 'f_probe_entry': BPF program load failed: Invalid argument
- `p-entry-root-20261002/guest.log`: libbpf: prog 'f_probe_entry': failed to load: -22
- `p-entry-root-20261002/qemu-exit-code.txt`: 1
- `p-entry-root-20261002/guest.log`: [    1.287249] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `p-entry-root-20261002/guest.log`: [    1.685880] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `p-entry-root-20261002.tar.gz:artifact-counts`: member_bytes=33270764
- `p-entry-root-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=6
- `p-entry-root-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The extract contains 32 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 64 regular files and read 4 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-entry-root-20261002.tar.gz.001.csv](p-entry-root-20261002.tar.gz.001.csv).
