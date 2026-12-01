# s-busybox-pointer-fields-20261003.tar.gz

Recorded 2026-10-10 from `results/s-busybox-pointer-fields-20261003.tar.gz`. Run date 2026-10-03 (name); workstream S; stored allocation 481,726,464 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The minimal guest's final `/f-exit` cannot use `ioperm` and init panics after
> `F_GUEST_END`. QEMU exits 0; the shared runner expects the debug-exit status
> 1 and therefore returns 1. All census load cases have already finished.
> The admission counts use their actual loader and stock-verifier results;
> they do not claim a successful shutdown or execution of the compiled bodies.
>
> Raw evidence is under `results/s-busybox-pointer-fields-20261003/`:
>
> - `control-shared/coverage.tsv`, `candidate-shared/coverage.tsv` and
>   `newly-admitted.tsv` contain the complete census and four-function delta.
> - `*/guests/*/guest.log`, `kernel-image.sha256`, `qemu-exit-code.txt` and
>   `initramfs.cpio.gz` retain the load evidence and guest input.
> - `paired-shared.py`, `run-driver.py`, `root-candidate.cpp` and
>   `koperation-ids.tsv` retain the compiler recipe; replay with
>   `python3 results/s-busybox-pointer-fields-20261003/paired-shared.py`.
>   The saved driver runs the existing MOV32 fallback and wide-shift pipeline,
>   with the committed case-ID parser fix. Both final coverage tables were
>   reprocessed from unchanged logs; `coverage-original-parser.tsv` is retained.
>   Counts and admitted identities do not change.
> - Generated assembly is compressed in place as `*/work/*/*.s.gz`.
>   Per-unit IR is deleted after both arms finish compiling it; unpacked guest
>   trees are removed after their archives are saved. Assembly compression
>   reclaims about 4.4 GB across the diagnostic and final pairs.

Recorded command/input/tool observations:

- `s-busybox-pointer-fields-20261003/candidate-focus/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `s-busybox-pointer-fields-20261003/candidate-focus/work/10615/codegen-asm.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=asm /workspaces/repository/results/s-busybox-pointer-fields-20261003/candidate-focus/work/10615/abi.bc -o /workspaces/repository/results/s-busybox-pointer-fields-20261003/candidate-focus/work/10615/codegen.s
- `s-busybox-pointer-fields-20261003/candidate-focus/work/10615/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/s-busybox-pointer-fields-20261003/candidate-focus/work/10615/abi.bc -o /workspaces/repository/results/s-busybox-pointer-fields-20261003/candidate-focus/objects/10615.o

Observed results (source statements, including failed attempts):

- `s-busybox-pointer-fields-20261003/candidate-focus/coverage.tsv`: counts.first_failure.unmapped_inline_asm=1
- `s-busybox-pointer-fields-20261003/candidate-focus/coverage.tsv`: counts.first_failure.unresolved_external_btf=1
- `s-busybox-pointer-fields-20261003/candidate-focus/coverage.tsv`: rows=4
- `s-busybox-pointer-fields-20261003/pilot.log`: DONE candidate-pilot compiled= 5 verified= 2
- `s-busybox-pointer-fields-20261003.tar.gz:artifact-counts`: regular_files=16374
- `s-busybox-pointer-fields-20261003.tar.gz:artifact-counts`: member_bytes=524691005

The extract contains 138,021 observation/field/table rows from 244 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 16,374 regular files and read 15,385 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [s-busybox-pointer-fields-20261003.tar.gz.001.csv](s-busybox-pointer-fields-20261003.tar.gz.001.csv), [s-busybox-pointer-fields-20261003.tar.gz.002.csv](s-busybox-pointer-fields-20261003.tar.gz.002.csv), [s-busybox-pointer-fields-20261003.tar.gz.003.csv](s-busybox-pointer-fields-20261003.tar.gz.003.csv), [s-busybox-pointer-fields-20261003.tar.gz.004.csv](s-busybox-pointer-fields-20261003.tar.gz.004.csv), [s-busybox-pointer-fields-20261003.tar.gz.005.csv](s-busybox-pointer-fields-20261003.tar.gz.005.csv), [s-busybox-pointer-fields-20261003.tar.gz.006.csv](s-busybox-pointer-fields-20261003.tar.gz.006.csv), [s-busybox-pointer-fields-20261003.tar.gz.007.csv](s-busybox-pointer-fields-20261003.tar.gz.007.csv), [s-busybox-pointer-fields-20261003.tar.gz.008.csv](s-busybox-pointer-fields-20261003.tar.gz.008.csv), [s-busybox-pointer-fields-20261003.tar.gz.009.csv](s-busybox-pointer-fields-20261003.tar.gz.009.csv), [s-busybox-pointer-fields-20261003.tar.gz.010.csv](s-busybox-pointer-fields-20261003.tar.gz.010.csv), [s-busybox-pointer-fields-20261003.tar.gz.011.csv](s-busybox-pointer-fields-20261003.tar.gz.011.csv), [s-busybox-pointer-fields-20261003.tar.gz.012.csv](s-busybox-pointer-fields-20261003.tar.gz.012.csv), [s-busybox-pointer-fields-20261003.tar.gz.013.csv](s-busybox-pointer-fields-20261003.tar.gz.013.csv), [s-busybox-pointer-fields-20261003.tar.gz.014.csv](s-busybox-pointer-fields-20261003.tar.gz.014.csv), [s-busybox-pointer-fields-20261003.tar.gz.015.csv](s-busybox-pointer-fields-20261003.tar.gz.015.csv), [s-busybox-pointer-fields-20261003.tar.gz.016.csv](s-busybox-pointer-fields-20261003.tar.gz.016.csv), [s-busybox-pointer-fields-20261003.tar.gz.017.csv](s-busybox-pointer-fields-20261003.tar.gz.017.csv).
