# v-typed-read-slices-20261015

Recorded 2026-10-10 from `results/v-typed-read-slices-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/TYPED-CONTAINER-READS-20261015.md](../../../experiments/v-verifier/TYPED-CONTAINER-READS-20261015.md):

> Raw `results/v-typed-read-slices-20261015/` contains final/proof KVM evidence, failed attempts, differential logs and compressed frozen tools/selected IR. WK full-run acceptance and common in-place execution remain pending. Latest WK113914 changes compiler and image together and reports12 own-body losses; its storage/authority/per-CPU repairs cannot be attributed to this isolated rule.

Recorded command/input/tool observations:

- `v-typed-read-slices-20261015/differential/wrong-map-serial.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `v-typed-read-slices-20261015/differential/untyped-control-serial.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `v-typed-read-slices-20261015/differential/container-reader-serial.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `v-typed-read-slices-20261015/verdicts-1.json.gz`: [0].failed_subprogram=null
- `v-typed-read-slices-20261015/verdicts-1.json.gz`: [1].failed_subprogram=null
- `v-typed-read-slices-20261015/verdicts-1.json.gz`: [0].admitted=true
- `v-typed-read-slices-20261015/verdicts-1.json.gz`: [0].subprogram_verdicts[0].function=fpstate_reset
- `v-typed-read-slices-20261015/verdicts-1.json.gz`: [0].subprogram_verdicts[0].raw_function=__wk_btf_667073746174655f7265736574
- `v-typed-read-slices-20261015/final/verdicts-2.json.gz`: [89].subprogram_verdicts[0].instruction=17
- `v-typed-read-slices-20261015/final/verdicts-2.json.gz`: [89].failed_subprogram=swake_up_locked
- `v-typed-read-slices-20261015/final/verdicts-2.json.gz`: [89].own_body_verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 479 regular files and read 328 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-typed-read-slices-20261015.001.csv](v-typed-read-slices-20261015.001.csv).
