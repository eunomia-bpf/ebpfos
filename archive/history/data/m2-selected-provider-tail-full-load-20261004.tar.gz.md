# m2-selected-provider-tail-full-load-20261004.tar.gz

Recorded 2026-10-10 from `results/m2-selected-provider-tail-full-load-20261004.tar.gz`. Run date 2026-10-04 (name); workstream M2; stored allocation 379,879,424 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/m2-busybox-f696-round-detail.md](../../../docs/history/m2-busybox-f696-round-detail.md):

> - `a9d4fad2` admitted provider propagation on the original pinned image: **869/1031 compiled, 203/1031 admitted** (+1/+2 versus 868/201; +1/+3 versus the prior published 868/200). A focused four-vCPU canonical-image guest admitted `shmem_symlink` and `filename_symlinkat` from U's compiled retry objects; `setup_arg_pages` failed. First failures: pointer type 193, libbpf open 189, external BTF 112, x86 94, reject 75, invalid access 74, inline asm 18, LLVM 16, unknown opcode 12, load 11, codegen 9, return ABI 9, call ABI 8, backend 5, memcpy 2, entry 1. Cut hub table, x86 split; 142 selected native-import denials; 3,938/770 static native sites in compiled/admitted objects. Complete table `results/m2-selected-provider-pinned-20261004/` combines 42 source batches. A fresh nine-batch four-vCPU full load of all 869 selected objects at `results/m2-selected-provider-full-load-20261004/` admitted 203, with zero per-root verdict changes. U's published 868/175 used a different generated-registration image. Latest separate composed run remains 25 substituted (+0), 22 exercised, 493 compiled calls, matching BusyBox output (`results/r-official200-route-20261004/final/`); composition was not rerun for these three additions. Arena compat isolates; it does not verify.
> - `418a1799934c` (per-function cut, pass `b691a79765ff`, driver `unrecorded`, preflight off, sections on, guest features `b10f15f42304`): compiled **881/1031**, stock verified **146/1031** (ordinary 881/146; dead-entry retry +0/+0); vs prior +13 compiled / +0 verified; first  [context excerpt ends]

Recorded command/input/tool observations:

- `m2-selected-provider-tail-full-load-20261004/guest-6/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-selected-provider-tail-full-load-20261004/guest-5/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026
- `m2-selected-provider-tail-full-load-20261004/guest-3/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct  4 06:28:18 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-selected-provider-tail-full-load-20261004/guest-6/guest.log`: OPEN_FAIL -95
- `m2-selected-provider-tail-full-load-20261004/guest-6/guest.log`: libbpf: object '13030__unit__cl': failed (-22) to create BPF token from '/sys/fs/bpf', skipping optional step...
- `m2-selected-provider-tail-full-load-20261004/guest-6/qemu-exit-code.txt`: 0
- `m2-selected-provider-tail-full-load-20261004/guest-6/guest.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `m2-selected-provider-tail-full-load-20261004/guest-6/guest.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `m2-selected-provider-tail-full-load-20261004.tar.gz:artifact-counts`: regular_files=1050
- `m2-selected-provider-tail-full-load-20261004.tar.gz:artifact-counts`: member_bytes=686672003
- `m2-selected-provider-tail-full-load-20261004.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=869

The extract contains 10,734 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,050 regular files and read 56 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-selected-provider-tail-full-load-20261004.tar.gz.001.csv](m2-selected-provider-tail-full-load-20261004.tar.gz.001.csv), [m2-selected-provider-tail-full-load-20261004.tar.gz.002.csv](m2-selected-provider-tail-full-load-20261004.tar.gz.002.csv).
