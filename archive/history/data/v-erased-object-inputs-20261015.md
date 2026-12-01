# v-erased-object-inputs-20261015

Recorded 2026-10-10 from `results/v-erased-object-inputs-20261015`. Run date 2026-10-15 (name); workstream V. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/v-verifier/ERASED-OBJECT-INPUTS-20261015.md](../../../experiments/v-verifier/ERASED-OBJECT-INPUTS-20261015.md):

> Raw `results/v-erased-object-inputs-20261015/`: paired plans/verdicts,
> KVM serial/archives, differential logs and checks.tar.gz with frozen sources,
> commands and hashes. Both arms use the same source authority/image; only
> this type rule and generic diagnostic optional-input selection differ.
> Borrowed ELF c46e44a960b1, boot88c947901ce9; Linux7.1.8#6, unchanged215e
> checker/budgets. Earlier failed map ownership, applet and corrupt serial exports
> are preserved without differential credit. Final chunk CRCs and gzip checksum
> pass. WK full-run acceptance and common in-place scheduler execution remain
> pending. No per-CPU or verifier change.

Recorded command/input/tool observations:

- `v-erased-object-inputs-20261015/differential/wrong-type-serial.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `v-erased-object-inputs-20261015/differential/attempt2-native-call-oracle-serial.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `v-erased-object-inputs-20261015/differential/wrong-map-serial.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `v-erased-object-inputs-20261015/verdicts-2.json.gz`: [0].subprogram_verdicts[0].verdict=rejected
- `v-erased-object-inputs-20261015/verdicts-2.json.gz`: [0].failed_subprogram=__bpf_trace_sched_wake_idle_without_ipi
- `v-erased-object-inputs-20261015/summary.json.gz`: newly_admitted=38
- `v-erased-object-inputs-20261015/verdicts-2.json.gz`: [0].admitted=false
- `v-erased-object-inputs-20261015/verdicts-2.json.gz`: [0].subprogram_verdicts[0].function=__bpf_trace_sched_wake_idle_without_ipi
- `v-erased-object-inputs-20261015/differential/typed-forwarding-execute.txt.gz`: case=4093 mode=14 calls=4094 result=1 status=0
- `v-erased-object-inputs-20261015/differential/typed-forwarding-execute.txt.gz`: case=4094 mode=21 calls=4095 result=1 status=0
- `v-erased-object-inputs-20261015/differential/typed-forwarding-execute.txt.gz`: case=4095 mode=22 calls=4096 result=1 status=0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 384 regular files and read 229 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [v-erased-object-inputs-20261015.001.csv](v-erased-object-inputs-20261015.001.csv), [v-erased-object-inputs-20261015.002.csv](v-erased-object-inputs-20261015.002.csv), [v-erased-object-inputs-20261015.003.csv](v-erased-object-inputs-20261015.003.csv), [v-erased-object-inputs-20261015.004.csv](v-erased-object-inputs-20261015.004.csv), [v-erased-object-inputs-20261015.005.csv](v-erased-object-inputs-20261015.005.csv), [v-erased-object-inputs-20261015.006.csv](v-erased-object-inputs-20261015.006.csv), [v-erased-object-inputs-20261015.007.csv](v-erased-object-inputs-20261015.007.csv), [v-erased-object-inputs-20261015.008.csv](v-erased-object-inputs-20261015.008.csv), [v-erased-object-inputs-20261015.009.csv](v-erased-object-inputs-20261015.009.csv), [v-erased-object-inputs-20261015.010.csv](v-erased-object-inputs-20261015.010.csv), [v-erased-object-inputs-20261015.011.csv](v-erased-object-inputs-20261015.011.csv), [v-erased-object-inputs-20261015.012.csv](v-erased-object-inputs-20261015.012.csv), [v-erased-object-inputs-20261015.013.csv](v-erased-object-inputs-20261015.013.csv), [v-erased-object-inputs-20261015.014.csv](v-erased-object-inputs-20261015.014.csv), [v-erased-object-inputs-20261015.015.csv](v-erased-object-inputs-20261015.015.csv), [v-erased-object-inputs-20261015.016.csv](v-erased-object-inputs-20261015.016.csv), [v-erased-object-inputs-20261015.017.csv](v-erased-object-inputs-20261015.017.csv), [v-erased-object-inputs-20261015.018.csv](v-erased-object-inputs-20261015.018.csv), [v-erased-object-inputs-20261015.019.csv](v-erased-object-inputs-20261015.019.csv).
