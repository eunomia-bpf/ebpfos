# p-kop-arg-clobber-20261003.tar.gz

Recorded 2026-10-10 from `results/p-kop-arg-clobber-20261003.tar.gz`. Run date 2026-10-03 (name); workstream P; stored allocation 58,896,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/p-planner/BUSYBOX-KOP-ARG-CLOBBERS.md](../../archive/experiments/p-planner/BUSYBOX-KOP-ARG-CLOBBERS.md):

> An embedded BPF KOperation call overwrites `r1` through `r5`. The compiler
> previously declared its argument registers as read-only inline-assembly
> inputs, allowing LLVM to keep live values there across the call. The generic
> lowering now ties each argument to an unused output and declares the remaining
> argument registers clobbered. The KOperation encoding, source function bodies,
> and stock verifier are unchanged. In the LLVM 18 backend fixture, the old
> one-argument constraint uses live `r2` after the call; the new constraint
> saves it in `r6` first (`results/p-kop-arg-clobber-20261003/fixture/`).

Recorded command/input/tool observations:

- `p-kop-arg-clobber-20261003/full/control-shared/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `p-kop-arg-clobber-20261003/full/control-shared/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `p-kop-arg-clobber-20261003/full/control-shared/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `p-kop-arg-clobber-20261003/full/control-shared/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `p-kop-arg-clobber-20261003/full/control-shared/guests/0/guest.log`: OPEN_FAIL -2
- `p-kop-arg-clobber-20261003/full/run.log`: DONE control-shared compiled= 225 verified= 76
- `p-kop-arg-clobber-20261003/full/run.log`: DONE candidate-shared compiled= 225 verified= 76
- `p-kop-arg-clobber-20261003/full/control-shared/guests/0/qemu-exit-code.txt`: 0
- `p-kop-arg-clobber-20261003.tar.gz:artifact-counts`: regular_files=8596
- `p-kop-arg-clobber-20261003.tar.gz:artifact-counts`: member_bytes=171672340
- `p-kop-arg-clobber-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=450

The extract contains 48,448 observation/field/table rows from 99 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,596 regular files and read 8,135 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [p-kop-arg-clobber-20261003.tar.gz.001.csv](p-kop-arg-clobber-20261003.tar.gz.001.csv), [p-kop-arg-clobber-20261003.tar.gz.002.csv](p-kop-arg-clobber-20261003.tar.gz.002.csv), [p-kop-arg-clobber-20261003.tar.gz.003.csv](p-kop-arg-clobber-20261003.tar.gz.003.csv), [p-kop-arg-clobber-20261003.tar.gz.004.csv](p-kop-arg-clobber-20261003.tar.gz.004.csv), [p-kop-arg-clobber-20261003.tar.gz.005.csv](p-kop-arg-clobber-20261003.tar.gz.005.csv), [p-kop-arg-clobber-20261003.tar.gz.006.csv](p-kop-arg-clobber-20261003.tar.gz.006.csv).
