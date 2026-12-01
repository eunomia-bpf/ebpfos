# r-busybox-root-default-20261003.tar.gz

Recorded 2026-10-10 from `results/r-busybox-root-default-20261003.tar.gz`. Run date 2026-10-03 (name); workstream R; stored allocation 2,289,664 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/busybox-checked-entry-default.md](../../../docs/history/runtime-before-end-state/busybox-checked-entry-default.md):

> | Entry state | BPF objects | Verifier admissions | Raw output |
> | --- | ---: | ---: | --- |
> | Unbound (`--checked-output-root 0`) | 130/1,021 | 20/1,021 | `results/r-busybox-root-paired-20261003/control/` |
> | Checked map, 16 × 4096 bytes (new default) | 130/1,021 | 31/1,021 | `results/r-busybox-root-default-20261003/candidate/` |

Recorded command/input/tool observations:

- `r-busybox-root-default-20261003/candidate/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-root-default-20261003/candidate/guests/1/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Fri Oct  2 19:40:21 UTC 2026
- `r-busybox-root-default-20261003/candidate/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/r-busybox-root-default-20261003/candidate/work/6345/abi.bc -o /workspaces/repository/results/r-busybox-root-default-20261003/candidate/objects/6345.o

Observed results (source statements, including failed attempts):

- `r-busybox-root-default-20261003/candidate/guests/0/guest.log`: libbpf: failed to find BTF for extern 'phys_base': -2
- `r-busybox-root-default-20261003/candidate/guests/0/guest.log`: OPEN_FAIL -2
- `r-busybox-root-default-20261003/candidate/whole-forms.tsv`: rows=52429
- `r-busybox-root-default-20261003/candidate/whole-forms.tsv`: counts.kind.module_asm=15375
- `r-busybox-root-default-20261003/candidate/whole-forms.tsv`: counts.kind.asm=32451
- `r-busybox-root-default-20261003.tar.gz:artifact-counts`: regular_files=2321
- `r-busybox-root-default-20261003.tar.gz:artifact-counts`: member_bytes=18459299
- `r-busybox-root-default-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=6

The extract contains 19,122 observation/field/table rows from 54 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 2,321 regular files and read 2,302 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-busybox-root-default-20261003.tar.gz.001.csv](r-busybox-root-default-20261003.tar.gz.001.csv), [r-busybox-root-default-20261003.tar.gz.002.csv](r-busybox-root-default-20261003.tar.gz.002.csv), [r-busybox-root-default-20261003.tar.gz.003.csv](r-busybox-root-default-20261003.tar.gz.003.csv).
