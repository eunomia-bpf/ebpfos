# Costs on the current 282-entry catalog image

Two ordinary native/compiled pairs reverse boot order. Whole-command ratios
to the same image's native Linux span BusyBox **0.979–1.098x**,
round-robin workers **0.871–2.115x**, pipe/syscalls
**1.032–1.107x**, and accounting **1.392–1.674x**.
The full variation and accounting cost remain. No scheduling/cache cause or
stable compiler price is isolated on this shared host. Four ordinary boots
pass 128 fixed jobs; all eight boots pass 256. [Ratios](catalog-cohort-ratios.csv),
[all jobs](catalog-cohort-workloads.csv).

A separate native/compiled pair measures two ordinary filesystem roots with
removable fentry/fexit observers only during fixed-job windows:

| Function | Copy | Native median ns | Compiled median ns | Native p99 ns | Compiled p99 ns |
|---|---:|---:|---:|---:|---:|
| get_next_ino | 1 | 80 | 60 | 610 | 180 |
| get_next_ino | 2 | 80 | 70 | 610 | 290 |
| has_pid_permissions | 1 | 100 | 100 | 310 | 150 |
| has_pid_permissions | 2 | 100 | 100 | 310 | 230 |

[Comparisons/sample counts](catalog-cohort-comparisons.csv),
[distributions](catalog-cohort-spans.csv),
[loss/exclusions](catalog-cohort-exclusions.csv). There are 7,808 paired
spans and 7,808 retained samples; every omission, unmatched event,
migration, context-switch exclusion and residual is reported; all are zero
here. Timestamp steps
and removable probes affect these spans. These are one observed guest pair,
without argument-stratified matching or an interrupted-call latency bound.
Neither new set_task_cpu nor the other 279 entries has a per-call price here.
Observation is not subtracted from timings. [Whole-job observation disturbance](catalog-cohort-observer-cost.csv)
compares counted/observed boots to the ordinary median, with sample counts;
boot/history/host effects are not isolated as probe-only overhead. The observed
native worker-job median is 1.705x its ordinary median, illustrating the
confounding variation. Lower instrumented ratios elsewhere do not prove probes
are free. The two filesystem roots retain 254/165 JIT bytes and 83/33 reported
processed instructions respectively; raw JIT dumps/exports and admission logs
are retained. No compiler transformation is inferred from favorable medians.

Raw: `results/ev-eval-20261016-34/`. Each boot uses four vCPUs, 2 GiB and actual before/after
TSC readbacks. Image SHA256:
`1f87687bce82d890bce59c55df9bc8243787feeb0c98cd20ff8224f76d4ecbd1`.
Linux reports 7.1.8 #6; Clang/LLD 18.1.3 and GCC 13.3.0 build evaluation
transport. RT's frozen LLVM 18.1.3/BPFv4 body objects are reused; manager and
observers use BPFv3. Runtime source, ABI header and authority objects come from
RT's catalog8459 archive; actual build dependencies/source and commands are
retained. The historical 2,048-subprogram cap differs from upstream 256;
the million-instruction limit and verifier semantics are unchanged.
This remains partial native Linux. No new kernel, verifier/JIT, product runtime,
write authority, budget, source policy or whole-image batch.

[Runner](../catalog_cohort_run.py), [reader](../catalog_cohort_report.py),
[observer](cohort_spans.bpf.c). Historical cohort readers/tables remain intact.
Reproduce with `python3 experiments/eval/catalog_cohort_report.py --raw results/ev-eval-20261016-34`.
