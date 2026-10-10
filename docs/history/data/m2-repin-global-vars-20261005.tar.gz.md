# m2-repin-global-vars-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-repin-global-vars-20261005.tar.gz`. Run date 2026-10-05 (name); lane M2; stored allocation 12,005,376 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Reporter repair preserves load/resolve import hubs after completed composition
> replaces the checkpoint.52 tests and the completed guest validate counts
> **+0 compiled /+0 admitted /+0 running**. Paired pin control **+0/+0**;
> composed delta unmeasured. Removed Python paths present0/82; none restored/called.
> One owned incremental kernel build reused with two jobs, shared kernel/gitlink
> untouched, stock verifier unchanged. Guest copies/retained hardlinks retired;
> completed results compressed; large IR/images on PVC only.
> Raw: results/m2-repin-global-vars-20261005.tar.gz.

Recorded command/input/tool observations:

- `m2-repin-global-vars-20261005/features/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #18 SMP PREEMPT Mon Oct  5 16:21:03 UTC 2026
- `m2-repin-global-vars-20261005/producer/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026
- `m2-repin-global-vars-20261005/producer/composed-guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 15:32:17 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-repin-global-vars-20261005/projection/report/end-to-end.tsv`: counts.first_failure_stage.load=676
- `m2-repin-global-vars-20261005/projection/report/end-to-end.tsv`: counts.first_failure_stage.codegen=174
- `m2-repin-global-vars-20261005/projection/report/end-to-end.tsv`: rows=994
- `m2-repin-global-vars-20261005/native/build.log`: Kernel: arch/x86/boot/bzImage is ready  (#18)
- `m2-repin-global-vars-20261005.tar.gz:artifact-counts`: regular_files=96
- `m2-repin-global-vars-20261005.tar.gz:artifact-counts`: member_bytes=52717647

The extract contains 53,534 observation/field/table rows from 44 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 96 regular files and read 88 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- m2-repin-global-vars-20261005/features/feature-bits.tsv: 768 rows disagree with the table header
- m2-repin-global-vars-20261005/features/feature-bits.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-repin-global-vars-20261005.tar.gz.001.csv](m2-repin-global-vars-20261005.tar.gz.001.csv), [m2-repin-global-vars-20261005.tar.gz.002.csv](m2-repin-global-vars-20261005.tar.gz.002.csv), [m2-repin-global-vars-20261005.tar.gz.003.csv](m2-repin-global-vars-20261005.tar.gz.003.csv), [m2-repin-global-vars-20261005.tar.gz.004.csv](m2-repin-global-vars-20261005.tar.gz.004.csv), [m2-repin-global-vars-20261005.tar.gz.005.csv](m2-repin-global-vars-20261005.tar.gz.005.csv), [m2-repin-global-vars-20261005.tar.gz.006.csv](m2-repin-global-vars-20261005.tar.gz.006.csv).
