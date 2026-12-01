# u-busybox-dec32-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-dec32-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 17,244,160 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-PERCPU-DEC32.md](../../archive/experiments/u-imports/BUSYBOX-PERCPU-DEC32.md):

> No compiled or admitted row changed. The first preflight blocker advanced
> for 17 selected roots. For `anon_pipe_write` in the pipe-write slice, it
> moved from `schedule`'s per-CPU decrement to x86 register operations in
> `__mutex_unlock_slowpath`. The slice remains 1/16 compiled and admitted;
> this is a preflight advance, not a compiled or execution gain. Synthetic
> entry admissions are not live compiled execution; arena compat isolation
> is not verification.
>
> Raw coverage, form table, compiler objects and guest logs:
> `results/u-busybox-dec32-20261003/full/`; saved control:
> `results/u-busybox-add32-20261003/full/`. Disposable assembly and guest
> image copies were removed.

Recorded command/input/tool observations:

- `u-busybox-dec32-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-dec32-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `u-busybox-dec32-20261003/full/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-dec32-20261003/full/work/6345/abi.bc -o /workspaces/repository/results/u-busybox-dec32-20261003/full/objects/6345.o

Observed results (source statements, including failed attempts):

- `u-busybox-dec32-20261003/full/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `u-busybox-dec32-20261003/full/guests/0/guest.log`: OPEN_FAIL -2
- `u-busybox-dec32-20261003/full/whole-forms.tsv`: rows=52429
- `u-busybox-dec32-20261003/full/whole-forms.tsv`: counts.kind.module_asm=15375
- `u-busybox-dec32-20261003/full/whole-forms.tsv`: counts.kind.asm=32451
- `u-busybox-dec32-20261003.tar.gz:artifact-counts`: member_bytes=57240438
- `u-busybox-dec32-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=5
- `u-busybox-dec32-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=130

The extract contains 19,179 observation/field/table rows from 55 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,099 regular files and read 1,953 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-busybox-dec32-20261003.tar.gz.001.csv](u-busybox-dec32-20261003.tar.gz.001.csv), [u-busybox-dec32-20261003.tar.gz.002.csv](u-busybox-dec32-20261003.tar.gz.002.csv).
