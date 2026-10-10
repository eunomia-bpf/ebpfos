# p-narrow-mov-20261005.tar.gz

Recorded 2026-10-10 from `results/p-narrow-mov-20261005.tar.gz`. Run date 2026-10-05 (name); lane P; stored allocation 15,339,520 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> Raw output: `results/p-narrow-mov-20261005.tar.gz`. No image or large IR is
> stored there. Current cohort objects remain compressed in the active P build
> directory; completed guest/function outputs and the superseded object archive
> are retired after measurement. One P kernel fixture build variant is retained.

Recorded command/input/tool observations:

- `p-narrow-mov-20261005/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 16:46:42 UTC 2026
- `p-narrow-mov-20261005/composed/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 16:46:42 UTC 2026
- `p-narrow-mov-20261005/stock/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 16:46:42 UTC 2026

Observed results (source statements, including failed attempts):

- `p-narrow-mov-20261005/composed/guest-wire.log`: COMPOSED_RESULT substituted=19 exercised=17 compiled_calls=2703 fallbacks=17 first_divergence=-1
- `p-narrow-mov-20261005/composed/guest.log`: COMPOSED_RESULT substituted=19 exercised=17 compiled_calls=2703 fallbacks=17 first_divergence=-1
- `p-narrow-mov-20261005/composed/guest-wire.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-narrow-mov-20261005/composed/guest-wire.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-narrow-mov-20261005/composed/guest-wire.log`: PROGRAM ebpfos_program PASS fd=8
- `p-narrow-mov-20261005/before-build.tsv`: outcomes[991].reason=<inline asm>:1:2: error: invalid register/token name
- `p-narrow-mov-20261005/before-build.tsv`: outcomes[992].reason=
- `p-narrow-mov-20261005/before-build.tsv`: outcomes[993].reason=

The extract contains 85,811 observation/field/table rows from 842 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,750 regular files and read 1,305 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- p-narrow-mov-20261005/affected.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-narrow-mov-20261005.tar.gz.001.csv](p-narrow-mov-20261005.tar.gz.001.csv), [p-narrow-mov-20261005.tar.gz.002.csv](p-narrow-mov-20261005.tar.gz.002.csv), [p-narrow-mov-20261005.tar.gz.003.csv](p-narrow-mov-20261005.tar.gz.003.csv), [p-narrow-mov-20261005.tar.gz.004.csv](p-narrow-mov-20261005.tar.gz.004.csv), [p-narrow-mov-20261005.tar.gz.005.csv](p-narrow-mov-20261005.tar.gz.005.csv), [p-narrow-mov-20261005.tar.gz.006.csv](p-narrow-mov-20261005.tar.gz.006.csv), [p-narrow-mov-20261005.tar.gz.007.csv](p-narrow-mov-20261005.tar.gz.007.csv), [p-narrow-mov-20261005.tar.gz.008.csv](p-narrow-mov-20261005.tar.gz.008.csv), [p-narrow-mov-20261005.tar.gz.009.csv](p-narrow-mov-20261005.tar.gz.009.csv).
