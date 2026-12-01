# u-busybox-addsign-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-addsign-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 4,632,576 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/BUSYBOX-ADD32-SIGN.md](../../archive/experiments/u-imports/BUSYBOX-ADD32-SIGN.md):

> The four new BPF objects are `atime_needs_update`, `inode_update_time`,
> `current_time`, and `inode_set_ctime_current`. Two fail verifier access checks
> and two stop on unresolved external BTF imports. No verifier admission or
> pipe-write slice function was gained. Raw coverage, compiler failures, and
> guest logs: baseline `results/u-busybox-ptr-xchg-20261003/candidate-full/`,
> candidate `results/u-busybox-addsign-20261003/candidate-full/`.

Recorded command/input/tool observations:

- `u-busybox-addsign-20261003/candidate-full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-addsign-20261003/candidate-full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `u-busybox-addsign-20261003/candidate-full/guests/2/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026

Observed results (source statements, including failed attempts):

- `u-busybox-addsign-20261003/candidate-full/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `u-busybox-addsign-20261003/candidate-full/guests/0/guest.log`: OPEN_FAIL -2
- `u-busybox-addsign-20261003/candidate-full/whole-forms.tsv`: rows=52639
- `u-busybox-addsign-20261003/candidate-full/whole-forms.tsv`: counts.kind.module_asm=15511
- `u-busybox-addsign-20261003/candidate-full/whole-forms.tsv`: counts.kind.asm=32515
- `u-busybox-addsign-20261003.tar.gz:artifact-counts`: member_bytes=31906224
- `u-busybox-addsign-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=8
- `u-busybox-addsign-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=4

The extract contains 64,407 observation/field/table rows from 87 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,818 regular files and read 4,786 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-busybox-addsign-20261003.tar.gz.001.csv](u-busybox-addsign-20261003.tar.gz.001.csv), [u-busybox-addsign-20261003.tar.gz.002.csv](u-busybox-addsign-20261003.tar.gz.002.csv), [u-busybox-addsign-20261003.tar.gz.003.csv](u-busybox-addsign-20261003.tar.gz.003.csv), [u-busybox-addsign-20261003.tar.gz.004.csv](u-busybox-addsign-20261003.tar.gz.004.csv), [u-busybox-addsign-20261003.tar.gz.005.csv](u-busybox-addsign-20261003.tar.gz.005.csv), [u-busybox-addsign-20261003.tar.gz.006.csv](u-busybox-addsign-20261003.tar.gz.006.csv), [u-busybox-addsign-20261003.tar.gz.007.csv](u-busybox-addsign-20261003.tar.gz.007.csv).
