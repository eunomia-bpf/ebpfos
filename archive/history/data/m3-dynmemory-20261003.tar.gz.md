# m3-dynmemory-20261003.tar.gz

Recorded 2026-10-10 from `results/m3-dynmemory-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M3; stored allocation 83,738,624 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m3-busybox-set/DYNAMIC-MEMORY.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/DYNAMIC-MEMORY.md):

> Raw coverage, compiler logs, BPF objects, pass-source snapshots, and
> guest logs: `results/m3-dynmemory-20261003/{control-full,full-final}/`.
> Generated assembly and guest images were removed to conserve disk.
> These are synthetic-entry load probes, not BusyBox calls executed in
> compiled form. Arena compatibility isolates state; it is not verification.

Recorded command/input/tool observations:

- `m3-dynmemory-20261003/control-full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `m3-dynmemory-20261003/control-full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `m3-dynmemory-20261003/control-full/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `m3-dynmemory-20261003/control-full/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `m3-dynmemory-20261003/control-full/guests/0/guest.log`: OPEN_FAIL -2
- `m3-dynmemory-20261003/control-full/whole-forms.tsv`: rows=52639
- `m3-dynmemory-20261003/control-full/whole-forms.tsv`: counts.kind.module_asm=15511
- `m3-dynmemory-20261003/control-full/whole-forms.tsv`: counts.kind.asm=32515
- `m3-dynmemory-20261003.tar.gz:artifact-counts`: member_bytes=292046671
- `m3-dynmemory-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=21
- `m3-dynmemory-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=481

The extract contains 88,069 observation/field/table rows from 116 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,592 regular files and read 8,028 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-dynmemory-20261003.tar.gz.001.csv](m3-dynmemory-20261003.tar.gz.001.csv), [m3-dynmemory-20261003.tar.gz.002.csv](m3-dynmemory-20261003.tar.gz.002.csv), [m3-dynmemory-20261003.tar.gz.003.csv](m3-dynmemory-20261003.tar.gz.003.csv), [m3-dynmemory-20261003.tar.gz.004.csv](m3-dynmemory-20261003.tar.gz.004.csv), [m3-dynmemory-20261003.tar.gz.005.csv](m3-dynmemory-20261003.tar.gz.005.csv), [m3-dynmemory-20261003.tar.gz.006.csv](m3-dynmemory-20261003.tar.gz.006.csv), [m3-dynmemory-20261003.tar.gz.007.csv](m3-dynmemory-20261003.tar.gz.007.csv), [m3-dynmemory-20261003.tar.gz.008.csv](m3-dynmemory-20261003.tar.gz.008.csv), [m3-dynmemory-20261003.tar.gz.009.csv](m3-dynmemory-20261003.tar.gz.009.csv).
