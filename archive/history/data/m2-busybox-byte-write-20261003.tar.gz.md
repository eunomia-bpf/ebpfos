# m2-busybox-byte-write-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-busybox-byte-write-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M2; stored allocation 49,954,816 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/m2-busybox-set/byte-write-round.md](../../../experiments/m2-busybox-set/byte-write-round.md):

> Raw table, compiler logs, objects, and guest logs:
> `results/m2-busybox-byte-write-20261003/full/`. Disposable assembly and
> initramfs archives were removed. These are synthetic entry loads, not
> composed BusyBox execution or live replacement. Arena compat isolation is
> not verification.

Recorded command/input/tool observations:

- `m2-busybox-byte-write-20261003/subset/work/11337/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-busybox-byte-write-20261003/subset/work/11337/abi.bc -o /workspaces/repository/results/m2-busybox-byte-write-20261003/subset/objects/11337.o
- `m2-busybox-byte-write-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `m2-busybox-byte-write-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-busybox-byte-write-20261003/subset/work/11337/codegen.log`: error: couldn't allocate output register for constraint 'q' at line 2156969068
- `m2-busybox-byte-write-20261003/subset/work/11337/codegen.log`: error: couldn't allocate output register for constraint 'q' at line 2156972961
- `m2-busybox-byte-write-20261003/subset/whole-forms.tsv`: rows=52429
- `m2-busybox-byte-write-20261003/subset/whole-forms.tsv`: counts.kind.module_asm=15375
- `m2-busybox-byte-write-20261003/subset/whole-forms.tsv`: counts.kind.asm=32451
- `m2-busybox-byte-write-20261003.tar.gz:artifact-counts`: member_bytes=155830512
- `m2-busybox-byte-write-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=14
- `m2-busybox-byte-write-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=326

The extract contains 33,142 observation/field/table rows from 78 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,544 regular files and read 3,151 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-busybox-byte-write-20261003.tar.gz.001.csv](m2-busybox-byte-write-20261003.tar.gz.001.csv), [m2-busybox-byte-write-20261003.tar.gz.002.csv](m2-busybox-byte-write-20261003.tar.gz.002.csv), [m2-busybox-byte-write-20261003.tar.gz.003.csv](m2-busybox-byte-write-20261003.tar.gz.003.csv), [m2-busybox-byte-write-20261003.tar.gz.004.csv](m2-busybox-byte-write-20261003.tar.gz.004.csv).
