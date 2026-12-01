# p-irq-family-20261013.tar.gz

Recorded 2026-10-10 from `results/p-irq-family-20261013.tar.gz`. Run date 2026-10-13 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/irq-family-20261013.md](../../../experiments/p-asm-files/irq-family-20261013.md):

> # IRQ family source-frame repair
>
> Raw: `results/p-irq-family-20261013/` (compressed, retained).
> Functions CSV, pairs CSV,
> summary CSV.
>
> | Rule | Functions newly admitted | Differential test |
> |---|---|---|
> | Match complete native frames per block; distinguish inline-asm tail hints from C tail transfers | WK pending; five additional originals compile in the isolated pair | Fresh IRQ family: 4,096 compiled observations match 1,024 native cases; 28 focused host controls pass |

Recorded command/input/tool observations:

- `p-irq-family-20261013/oracle/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #14 SMP PREEMPT Mon Oct 12 03:37:13 UTC 2026
- `p-irq-family-20261013/candidate/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-irq-family-20261013/irq-import-readback.log.gz`: !2 = distinct !DICompileUnit(language: DW_LANG_C11, file: !3, producer: "Ubuntu clang version 18.1.3 (1ubuntu1)", isOptimized: true, runtimeVersion: 0, emissionKind: FullDebug, globals: !4, splitDebugInlining: false, nameTableKind: None)

Observed results (source statements, including failed attempts):

- `p-irq-family-20261013/python-shadow-diagnostic.log.gz`: ImportError: dynamic module does not define module export function (PyInit_types)
- `p-irq-family-20261013/old-tail-test-expectation.log.gz`: AssertionError: ('tail_kind', '')
- `p-irq-family-20261013/1233/before/outcome.json.gz`: status=assembly-requirements
- `p-irq-family-20261013/1233/after/outcome.json.gz`: status=compiled
- `p-irq-family-20261013/2537/before/outcome.json.gz`: status=assembly-requirements
- `p-irq-family-20261013/5038/after/outcome.json.gz`: status=compiled
- `p-irq-family-20261013/8974/before/outcome.json.gz`: status=assembly-requirements
- `p-irq-family-20261013/8974/after/outcome.json.gz`: status=compiled

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 5,364 regular files and read 641 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-irq-family-20261013.tar.gz.001.csv](p-irq-family-20261013.tar.gz.001.csv).
