# m2-busybox-global-data-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-busybox-global-data-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M2; stored allocation 1,265,664 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/global-data-probe-round.md](../../../experiments/m2-busybox-set/global-data-probe-round.md):

> The remaining 15 formerly skipped-map cases advance to normal verifier
> checks: nine invalid scalar accesses, five pointer-type failures, and one
> line-info failure. The generated BPF instructions were unchanged; this is a
> target-capability correction in the compiler's load path. Compiler identity
> remains Clang/LLVM 18.1.3; the guest uses libbpf 1.8.0 built from the pinned
> kernel source with the probe correction. Raw coverage, object links, guest
> logs, and inputs: `results/m2-busybox-global-data-20261003/full/`.

Recorded command/input/tool observations:

- `m2-busybox-global-data-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-global-data-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-busybox-global-data-20261003/full/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `m2-busybox-global-data-20261003/full/guests/0/guest.log`: OPEN_FAIL -2
- `m2-busybox-global-data-20261003/full/guests/0/qemu-exit-code.txt`: 0
- `m2-busybox-global-data-20261003/full/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-busybox-global-data-20261003/full/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-busybox-global-data-20261003.tar.gz:artifact-counts`: regular_files=20
- `m2-busybox-global-data-20261003.tar.gz:artifact-counts`: member_bytes=7330928
- `m2-busybox-global-data-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=6

The extract contains 4,331 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 20 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-busybox-global-data-20261003.tar.gz.001.csv](m2-busybox-global-data-20261003.tar.gz.001.csv).
