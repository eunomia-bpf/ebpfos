# m3-slice-runtime-20261003.tar.gz

Recorded 2026-10-10 from `results/m3-slice-runtime-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M3; stored allocation 258,048 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/m3-busybox-set/SLICE-RUNTIME-POINTER.md](../../../docs/history/toolchain-before-end-state/m3-busybox-set/SLICE-RUNTIME-POINTER.md):

> Raw focused compiler and guest output:
> `results/m3-slice-runtime-20261003/focused/`.
> Raw slice coverage, compiler logs, and guest log:
> `results/m3-slice-runtime-20261003/slice/`.
> These are standalone synthetic-entry loads, not composed BusyBox execution.

Recorded command/input/tool observations:

- `m3-slice-runtime-20261003/focused/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m3-slice-runtime-20261003/slice/guests/0/guest.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 16:38:44 UTC 2026
- `m3-slice-runtime-20261003/slice/work/4763/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m3-slice-runtime-20261003/slice/work/4763/callbacks.bc -o /workspaces/repository/results/m3-slice-runtime-20261003/slice/objects/4763.o

Observed results (source statements, including failed attempts):

- `m3-slice-runtime-20261003/focused/guests/0/guest.log`: OPEN_FAIL -95
- `m3-slice-runtime-20261003/slice/guests/0/guest.log`: libbpf: object '5041__unit__clo': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `m3-slice-runtime-20261003/focused/guests/0/qemu-exit-code.txt`: 0
- `m3-slice-runtime-20261003/focused/guests/0/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m3-slice-runtime-20261003/focused/guests/0/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m3-slice-runtime-20261003.tar.gz:artifact-counts`: regular_files=162
- `m3-slice-runtime-20261003.tar.gz:artifact-counts`: member_bytes=753076
- `m3-slice-runtime-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4

The extract contains 575 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 162 regular files and read 157 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m3-slice-runtime-20261003.tar.gz.001.csv](m3-slice-runtime-20261003.tar.gz.001.csv).
