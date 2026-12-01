# v-enclosing-window-regressions-20261015

Recorded 2026-10-10 from `results/v-enclosing-window-regressions-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/ENCLOSING-WINDOW-REGRESSIONS-20261015.md](../../../experiments/v-verifier/ENCLOSING-WINDOW-REGRESSIONS-20261015.md):

> Raw `results/v-enclosing-window-regressions-20261015/`: final guest3 triplets,
> corrected PoC under poc-corrected/, differential serial/chunk-checked gzip,
> frozen sources/tools/commands in checks.tar.gz. ELF c46e44a960b1,
> boot88c947901ce9, unchanged215e checker/budgets. An earlier type-only diagnostic
> found a caller authority refusal; its textual summary remains but its numbered
> raw guest was inadvertently overwritten, so it supplies no accepted result.
> Final PoC/frontier/differential evidence is retained completely and separately.

Recorded command/input/tool observations:

- `v-enclosing-window-regressions-20261015/differential/window-serial.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `v-enclosing-window-regressions-20261015/verdicts-3.json.gz`: [0].failed_subprogram=null
- `v-enclosing-window-regressions-20261015/verdicts-3.json.gz`: [1].failed_subprogram=null
- `v-enclosing-window-regressions-20261015/summary.json.gz`: admitted=1
- `v-enclosing-window-regressions-20261015/verdicts-3.json.gz`: [0].admitted=false
- `v-enclosing-window-regressions-20261015/initial-typed-caller/verdicts-2.json.gz`: [1].subprogram_verdicts[3].verdict=admitted
- `v-enclosing-window-regressions-20261015/initial-typed-caller/verdicts-2.json.gz`: [1].failed_subprogram=null
- `v-enclosing-window-regressions-20261015/initial-typed-caller/verdicts-2.json.gz`: [1].own_body_verdict=admitted

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 73 regular files and read 40 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-enclosing-window-regressions-20261015.001.csv](v-enclosing-window-regressions-20261015.001.csv), [v-enclosing-window-regressions-20261015.002.csv](v-enclosing-window-regressions-20261015.002.csv), [v-enclosing-window-regressions-20261015.003.csv](v-enclosing-window-regressions-20261015.003.csv), [v-enclosing-window-regressions-20261015.004.csv](v-enclosing-window-regressions-20261015.004.csv), [v-enclosing-window-regressions-20261015.005.csv](v-enclosing-window-regressions-20261015.005.csv).
