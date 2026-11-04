# contributor-char-generated-20261001T192509Z.tar.gz

Recorded 2026-10-10 from `results/omp-char-generated-20261001T192509Z.tar.gz`. Run date 2026-10-01T19:25:09Z (name); lane contributor; stored allocation 36,188,160 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/difftest/STATUS.md](../../../docs/history/toolchain-before-end-state/difftest/STATUS.md):

> Generated-package differential (lane M3, same driver): the char package
> emitted by `tools/componentizer/package/build.py` from `drivers/char/mem.c`
> (`null_fops+zero_fops+full_fops`, mask `0xce`) reproduces the same defect —
> its `wrapper.py` still carried the pre-fix `steps = 4` / 16384-byte clamp, so
> seed 7/300 ops diverged at `V 24576` (component returned 16384). Raising the
> generated wrapper to 16 pages / 65536 B (`tools/componentizer/package/
> wrapper.py`) and rescaling gives 0 divergences at seed 7/300, seed 99/500 and
> seed 1234/800 (`DIFTTEST_KVM_PASS`, `GUEST_LINUX_RC=0`):
> `results/omp-char-generated-20261001T192509Z/{run2,run3,run4}/difftest/console.log`.
> Run 1 (pre-fix, divergence) is kept as raw evidence at `.../difftest/`.

Recorded command/input/tool observations:

- `omp-char-generated-20261001T192509Z/run4/difftest/console.log`: [    0.000000] Linux version 7.1.8-00173-gc96ad6a5acc2 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #56 SMP PREEMPT_DYNAMIC Thu Oct  1 20:39:24 UTC 2026
- `omp-char-generated-20261001T192509Z/run3/difftest/console.log`: Booting from ROM...[    0.000000] Linux version 7.1.8-00166-g2400d1dfff70-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #52 SMP PREEMPT_DYNAMIC Thu Oct  1 19:43:37 UTC 2026
- `omp-char-generated-20261001T192509Z/difftest/console.log`: Booting from ROM...[    0.000000] Linux version 7.1.8-00164-g60582a46a395-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-nr66j) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #51 SMP PREEMPT_DYNAMIC Thu Oct  1 19:30:47 UTC 2026

Observed results (source statements, including failed attempts):

- `omp-char-generated-20261001T192509Z/run4/difftest/console.log`: mount: mounting sysfs on /sys failed: No such file or directory
- `omp-char-generated-20261001T192509Z/run.log`: DIFTTEST_KVM_FAIL char adapter=component seed=7 qemu=0 out=/workspaces/repository/results/contributor-char-generated-20261001T192509Z/difftest
- `omp-char-generated-20261001T192509Z/run4/difftest/console.log`: [    2.250069] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `omp-char-generated-20261001T192509Z/run4/difftest/console.log`: [    2.270741] busybox (69) used greatest stack depth: 13848 bytes left
- `omp-char-generated-20261001T192509Z.tar.gz:artifact-counts`: member_bytes=124580273
- `omp-char-generated-20261001T192509Z.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=19
- `omp-char-generated-20261001T192509Z.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=1

The extract contains 441 observation/field/table rows from 4 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 4,318 regular files and read 45 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [contributor-char-generated-20261001T192509Z.tar.gz.001.csv](omp-char-generated-20261001T192509Z.tar.gz.001.csv).
