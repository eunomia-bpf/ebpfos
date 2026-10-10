# p-ir-debug-linkage-20261002.tar.gz

Recorded 2026-10-10 from `results/p-ir-debug-linkage-20261002.tar.gz`. Run date 2026-10-02 (name); lane P; stored allocation 17,719,296 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/ir-debug-linkage.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/p-entry-root/ir-debug-linkage.md):

> With `P_ROOT_INTERNALIZE_TARGET=1`, both saved source closures pass `opt
> -passes=p-entry-root,verify`, disassemble without invalid-debug warnings,
> and emit exactly the same BPF disassembly as the prior text-edited objects.
> The BTF FUNC records also match: `hrtimer_active` id 43, proto 42, static
> linkage 0; `xfrm_policy_lookup_inexact_addr` id 61, proto 48, static linkage
> 0. Raw IR, objects, disassembly comparisons, BTF reader output, initramfs and
> full guest logs are under `results/p-ir-debug-linkage-20261002/`.

Recorded command/input/tool observations:

- `p-ir-debug-linkage-20261002/timer-build/guest.log`: [    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026
- `p-ir-debug-linkage-20261002/xfrm-build/guest.log`: Booting from ROM...
[    0.000000] Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT_DYNAMIC Fri Oct  2 04:42:15 UTC 2026

Observed results (source statements, including failed attempts):

- `p-ir-debug-linkage-20261002/timer-build/guest.log`: libbpf: prog 'f_probe_entry': BPF program load failed: Permission denied
- `p-ir-debug-linkage-20261002/timer-build/guest.log`: libbpf: prog 'f_probe_entry': failed to load: -13
- `p-ir-debug-linkage-20261002/xfrm-btf-linkage.tsv`: rows=2
- `p-ir-debug-linkage-20261002/entry-btf-linkage.tsv`: rows=4
- `p-ir-debug-linkage-20261002/timer-build/qemu-exit-code.txt`: 1
- `p-ir-debug-linkage-20261002.tar.gz:artifact-counts`: member_bytes=32247205
- `p-ir-debug-linkage-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=3
- `p-ir-debug-linkage-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=8

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 80 regular files and read 11 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-ir-debug-linkage-20261002/xfrm-btf-linkage.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-ir-debug-linkage-20261002/entry-btf-linkage.tsv: no unambiguous named header; cells retained by position, column meanings need review
- p-ir-debug-linkage-20261002/timer-btf-linkage.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-ir-debug-linkage-20261002.tar.gz.001.csv](p-ir-debug-linkage-20261002.tar.gz.001.csv).
