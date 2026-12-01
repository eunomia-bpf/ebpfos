# r-scalar-root-20261003.tar.gz

Recorded 2026-10-10 from `results/r-scalar-root-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 9,199,616 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/function-route-result.md](../../../docs/history/runtime-before-end-state/function-route-result.md):

> The target is pure scalar code and this run checks route use and workload
> continuity. It does not compare every returned scalar with native or measure
> a composed BusyBox call share. The latest complete old-image set census remains
> 163/1,021 BPF compiled and 51/1,021 stock-verifier admissions
> (`results/r-scalar-root-20261003/full/coverage.tsv`); this route step changes
> those counts by **+0 compiled, +0 verified**. It changes observed compiled
> calls in this targeted guest from zero to 43.
> The repository `make kvm-test` gate also passed all 10 real-KVM cases with
> this change (`results/kvm-test-20261003T073848Z/`).

Recorded command/input/tool observations:

- `r-scalar-root-20261003/full/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-scalar-root-20261003/full/work/14351/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-scalar-root-20261003/full/work/14351/abi.bc -o /workspaces/repository/results/r-scalar-root-20261003/full/objects/14351.o
- `r-scalar-root-20261003/full/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-scalar-root-20261003/full/work/3551/abi.bc -o /workspaces/repository/results/r-scalar-root-20261003/full/objects/3551.o

Observed results (source statements, including failed attempts):

- `r-scalar-root-20261003/full/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `r-scalar-root-20261003/full/guests/0/guest.log`: OPEN_FAIL -2
- `r-scalar-root-20261003/full/whole-forms.tsv`: rows=52429
- `r-scalar-root-20261003/full/whole-forms.tsv`: counts.kind.module_asm=15375
- `r-scalar-root-20261003/full/whole-forms.tsv`: counts.kind.asm=32451
- `r-scalar-root-20261003.tar.gz:artifact-counts`: regular_files=5551
- `r-scalar-root-20261003.tar.gz:artifact-counts`: member_bytes=69732163
- `r-scalar-root-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=21

The extract contains 51,799 observation/field/table rows from 139 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 5,551 regular files and read 5,489 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-scalar-root-20261003.tar.gz.001.csv](r-scalar-root-20261003.tar.gz.001.csv), [r-scalar-root-20261003.tar.gz.002.csv](r-scalar-root-20261003.tar.gz.002.csv), [r-scalar-root-20261003.tar.gz.003.csv](r-scalar-root-20261003.tar.gz.003.csv), [r-scalar-root-20261003.tar.gz.004.csv](r-scalar-root-20261003.tar.gz.004.csv), [r-scalar-root-20261003.tar.gz.005.csv](r-scalar-root-20261003.tar.gz.005.csv), [r-scalar-root-20261003.tar.gz.006.csv](r-scalar-root-20261003.tar.gz.006.csv).
