# u-busybox-main-20261002.tar.gz

Recorded 2026-10-10 from `results/u-busybox-main-20261002.tar.gz`. Run date 2026-10-02 (name); lane U; stored allocation 174,211,072 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/u-imports/BUSYBOX-MACHINE.md](../../../experiments/u-imports/BUSYBOX-MACHINE.md):

> Raw trace, exact joins, compiler rows, paired guest logs and input identities:
> `results/u-busybox-main-20261002/`. Control and candidate source snapshots
> are `d071be515afa6cc963bbc02dc9cded65837eb41a` and
> `018205a929a0d0d2413f8ee9538f095b81454e91`; the latter changes only
> the machine pass's BTF declaration metadata from the former, and the control
> does not enable that pass. The final committed pass sources match these
> snapshots. Both guest arms report four CPUs and `F_GUEST_END`.

Recorded command/input/tool observations:

- `u-busybox-main-20261002/ktime_get.codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj results/u-busybox-main-20261002/ktime_get.p.bc -o results/u-busybox-main-20261002/ktime_get.o
- `u-busybox-main-20261002/candidate-btf/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Fri Oct  2 21:07:47 UTC 2026
- `u-busybox-main-20261002/candidate-btf/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Fri Oct  2 21:07:47 UTC 2026

Observed results (source statements, including failed attempts):

- `u-busybox-main-20261002/ktime_get.codegen.log`: LLVM ERROR: Not supported instr: <MCInst 26>
- `u-busybox-main-20261002/candidate-btf/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `u-busybox-main-20261002/whole-forms.tsv`: rows=52505
- `u-busybox-main-20261002/whole-forms.tsv`: counts.kind.module_asm=15395
- `u-busybox-main-20261002/whole-forms.tsv`: counts.kind.asm=32499
- `u-busybox-main-20261002.tar.gz:artifact-counts`: member_bytes=1322053277
- `u-busybox-main-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=406
- `u-busybox-main-20261002.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=11

The extract contains 147,963 observation/field/table rows from 91 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 3,501 regular files and read 2,769 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- u-busybox-main-20261002/koperation-ids-matching.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-busybox-main-20261002.tar.gz.001.csv](u-busybox-main-20261002.tar.gz.001.csv), [u-busybox-main-20261002.tar.gz.002.csv](u-busybox-main-20261002.tar.gz.002.csv), [u-busybox-main-20261002.tar.gz.003.csv](u-busybox-main-20261002.tar.gz.003.csv), [u-busybox-main-20261002.tar.gz.004.csv](u-busybox-main-20261002.tar.gz.004.csv), [u-busybox-main-20261002.tar.gz.005.csv](u-busybox-main-20261002.tar.gz.005.csv), [u-busybox-main-20261002.tar.gz.006.csv](u-busybox-main-20261002.tar.gz.006.csv), [u-busybox-main-20261002.tar.gz.007.csv](u-busybox-main-20261002.tar.gz.007.csv), [u-busybox-main-20261002.tar.gz.008.csv](u-busybox-main-20261002.tar.gz.008.csv), [u-busybox-main-20261002.tar.gz.009.csv](u-busybox-main-20261002.tar.gz.009.csv), [u-busybox-main-20261002.tar.gz.010.csv](u-busybox-main-20261002.tar.gz.010.csv), [u-busybox-main-20261002.tar.gz.011.csv](u-busybox-main-20261002.tar.gz.011.csv), [u-busybox-main-20261002.tar.gz.012.csv](u-busybox-main-20261002.tar.gz.012.csv), [u-busybox-main-20261002.tar.gz.013.csv](u-busybox-main-20261002.tar.gz.013.csv), [u-busybox-main-20261002.tar.gz.014.csv](u-busybox-main-20261002.tar.gz.014.csv), [u-busybox-main-20261002.tar.gz.015.csv](u-busybox-main-20261002.tar.gz.015.csv).
