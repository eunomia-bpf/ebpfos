# v-trace-record-views-20261015

Recorded 2026-10-10 from `results/v-trace-record-views-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/ESCAPING-RECORD-SCALARS-20261015.md](../../../experiments/v-verifier/ESCAPING-RECORD-SCALARS-20261015.md):

> Per-function checks/costs: net16
> added checks/401 static BPF slots over separately emitted objects; linked
> readers may merge. Static NULL proofs remain; runtime cost is unmeasured.
> Counts. Known rwlock storage
> regressions remain U's repair; U's iterator cleanup is pushed.
>
> Raw `results/v-trace-record-views-20261015/` retains compressed failed/final
> preparations, KVM logs, authority, exact objects and build archive. Canonical
> IR, BTF and images remain in place.

Recorded command/input/tool observations:

- `v-trace-record-views-20261015/differential/wrong-map-serial.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `v-trace-record-views-20261015/differential/live-reference-serial.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `v-trace-record-views-20261015/differential/untyped-control-serial.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `v-trace-record-views-20261015/differential/wrong-map-execute.txt.gz`: libbpf: prog 'container_probe': BPF program load failed: -EACCES
- `v-trace-record-views-20261015/differential/wrong-map-execute.txt.gz`: libbpf: prog 'container_probe': failed to load: -EACCES
- `v-trace-record-views-20261015/summary.json.gz`: newly_admitted=0
- `v-trace-record-views-20261015/final/verdicts-2.json.gz`: [35].subprogram_verdicts[0].instruction=29
- `v-trace-record-views-20261015/final/verdicts-2.json.gz`: [35].failed_subprogram=trace_raw_output_ipi_send_cpu
- `v-trace-record-views-20261015/final/verdicts-2.json.gz`: [35].own_body_verdict=rejected

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 357 regular files and read 282 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-trace-record-views-20261015.001.csv](v-trace-record-views-20261015.001.csv), [v-trace-record-views-20261015.002.csv](v-trace-record-views-20261015.002.csv), [v-trace-record-views-20261015.003.csv](v-trace-record-views-20261015.003.csv), [v-trace-record-views-20261015.004.csv](v-trace-record-views-20261015.004.csv).
