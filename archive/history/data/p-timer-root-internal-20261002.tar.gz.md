# p-timer-root-internal-20261002.tar.gz

Recorded 2026-10-10 from `results/p-timer-root-internal-20261002.tar.gz`. Run date 2026-10-02 (name); workstream P; stored allocation 19,369,984 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/local-btf-linkage.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/local-btf-linkage.md):

> Raw metadata comparisons and the rejected-global input are under
> `results/p-local-btf-20261002/`; the rebuilt timer and xfrm objects and full
> guest logs are under `results/p-timer-root-internal-20261002/` and
> `results/p-entry-root-local-20261002/`. The helper corrects linkage metadata;
> it does not supply a live state root, an arena pointer graph, or a proof of
> the source retry loop.

Recorded command/input/tool observations:

- `p-timer-root-internal-20261002/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026
- `p-timer-root-internal-20261002/guest-local.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026

Observed results (source statements, including failed attempts):

- `p-timer-root-internal-20261002/guest.log`: libbpf: prog 'f_probe_entry': BPF program load failed: Permission denied
- `p-timer-root-internal-20261002/guest.log`: libbpf: prog 'f_probe_entry': failed to load: -13
- `p-timer-root-internal-20261002/qemu-exit-code.txt`: 1
- `p-timer-root-internal-20261002/guest.log`: [    1.816074] i2c i2c-0: Memory type 0x07 not supported yet, not instantiating SPD
- `p-timer-root-internal-20261002/guest.log`: [    2.007618] kwatchdog (81) used greatest stack depth: 15520 bytes left
- `p-timer-root-internal-20261002.tar.gz:artifact-counts`: member_bytes=30372435
- `p-timer-root-internal-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=5
- `p-timer-root-internal-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=2

The extract contains 49 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 57 regular files and read 8 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-timer-root-internal-20261002.tar.gz.001.csv](p-timer-root-internal-20261002.tar.gz.001.csv).
