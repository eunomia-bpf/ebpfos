# u-busybox-dead-code-20261003.tar.gz

Recorded 2026-10-10 from `results/u-busybox-dead-code-20261003.tar.gz`. Run date 2026-10-03 (name); workstream U; stored allocation 42,704,896 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/p-planner/BUSYBOX-IDENTITY-GLOBALS.md](../../archive/experiments/p-planner/BUSYBOX-IDENTITY-GLOBALS.md):

> The latest complete control is
> `results/u-busybox-dead-code-20261003/full/coverage.tsv`; this candidate is
> `results/p-identity-20261003/full/coverage.tsv`. Both select the same 990
> BusyBox-traced function names from the same Clang/LLVM 18.1.3 optimized IR and
> Linux 7.1.8 four-vCPU KVM image (SHA-256
> `6660ff9e18aa5198ba5b05c5bcc414f9516faea62114288feeb297a5d66e0697`).
> Both use the same generated form table, checked entry map, options, and pass
> source snapshots except `arena_abi_pass.cpp`; both guest batches ended with
> `F_GUEST_END`. The candidate kept BPF compilation at **156/990** and raised
> stock-verifier admissions from **53/990 to 54/990**, with no lost admissions.
> The only new pass is `memfd_check_seals_mmap` (ID 12590): its copied
> `shmem_aops` initializer previously imported `noop_dirty_folio` through BTF;
> the source unit only compares the table's address. It now loads and passes the
> stock verifier. Five other unresolved BTF cases remain in this candidate.

Recorded command/input/tool observations:

- `u-busybox-dead-code-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 04:29:07 UTC 2026
- `u-busybox-dead-code-20261003/full/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sat Oct  3 04:29:07 UTC 2026
- `u-busybox-dead-code-20261003/full/work/12871/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/u-busybox-dead-code-20261003/full/work/12871/abi.bc -o /workspaces/repository/results/u-busybox-dead-code-20261003/full/objects/12871.o

Observed results (source statements, including failed attempts):

- `u-busybox-dead-code-20261003/full/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `u-busybox-dead-code-20261003/full/guests/0/guest.log`: OPEN_FAIL -2
- `u-busybox-dead-code-20261003/full/whole-forms.tsv`: rows=52587
- `u-busybox-dead-code-20261003/full/whole-forms.tsv`: counts.kind.module_asm=15472
- `u-busybox-dead-code-20261003/full/whole-forms.tsv`: counts.kind.asm=32504
- `u-busybox-dead-code-20261003.tar.gz:artifact-counts`: member_bytes=147508833
- `u-busybox-dead-code-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=14
- `u-busybox-dead-code-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=312

The extract contains 76,695 observation/field/table rows from 237 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 7,704 regular files and read 7,349 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-busybox-dead-code-20261003.tar.gz.001.csv](u-busybox-dead-code-20261003.tar.gz.001.csv), [u-busybox-dead-code-20261003.tar.gz.002.csv](u-busybox-dead-code-20261003.tar.gz.002.csv), [u-busybox-dead-code-20261003.tar.gz.003.csv](u-busybox-dead-code-20261003.tar.gz.003.csv), [u-busybox-dead-code-20261003.tar.gz.004.csv](u-busybox-dead-code-20261003.tar.gz.004.csv), [u-busybox-dead-code-20261003.tar.gz.005.csv](u-busybox-dead-code-20261003.tar.gz.005.csv), [u-busybox-dead-code-20261003.tar.gz.006.csv](u-busybox-dead-code-20261003.tar.gz.006.csv), [u-busybox-dead-code-20261003.tar.gz.007.csv](u-busybox-dead-code-20261003.tar.gz.007.csv), [u-busybox-dead-code-20261003.tar.gz.008.csv](u-busybox-dead-code-20261003.tar.gz.008.csv).
