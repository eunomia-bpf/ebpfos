# Costs of the frozen 281-entry selection

Two ordinary native/compiled pairs run the same BusyBox, round-robin,
accounting and pipe jobs; order reverses for the second pair. Across both
copies and pairs, whole-command ratios to same-image native are BusyBox
0.922–1.005x, round-robin 0.577–1.055x, accounting 1.660–1.814x and
pipe 1.005–1.116x. [All ratios/sample counts](current-cohort-ratios.csv),
[all 256 jobs](current-cohort-workloads.csv). The accounting slowdown and worker
variation remain visible. No scheduling/cache cause or stable compiler price
is inferred, and favorable BusyBox ratios do not supersede slower earlier
cohorts. Counted and observed arms are separate from ordinary timing.

A separate native/compiled pair times only the two new filesystem entries,
with fentry/fexit observation restricted to fixed-work windows:

| Entry | Native median | First copy | Second copy | Native p99 | Compiled p99, first/second |
|---|---:|---:|---:|---:|---:|
| get_next_ino |55 ns|130 ns|60 ns|590 ns|830/870 ns|
| has_pid_permissions |100 ns|130 ns|130 ns|420 ns|570/750 ns|

[Comparisons and sample counts](current-cohort-comparisons.csv),
[all distributions](current-cohort-spans.csv),
[loss/exclusion accounting](current-cohort-exclusions.csv). All 7,808 observed
spans are paired and retained: no reservoir omissions, task-switch/migration
exclusions, unmatched calls or residual entries. Native sample counts are
1,984/1,920; each compiled copy has 992/960. This is one observed guest pair,
not an argument-stratified comparison or a bound on interrupted-call latency.
Tracing affects the span and is not subtracted. The two copies have identical
ELF inputs, but get_next_ino medians differ by 70 ns; the complete 5–75 ns
median-difference range stays. Global state, contexts, placement and history
are not isolated causes. No compiler edit selects the faster copy.

The roots remain 254/165 JIT bytes and process 83/33 verifier instructions.
RT's [actual code inspection](../../rt-live/busybox-arrivals-analysis.md)
retains the native/JIT instructions, guarded reads, register saves and source
counter operations. These observations do not attribute the whole-cohort
accounting cost to either filesystem entry. Per-call costs for the other 279
entries remain unmeasured in this experiment.

Raw: `results/ev-eval-20261016-23/`. Eight serial four-vCPU/2 GiB KVM guests
retain actual TSC before/after readbacks. Image SHA256:
`6d83e7d9698d74e344faa149337e50960726bc8917da48ee1bb6177110ce7481`.
Linux reports 7.1.8 #6 with an inherited historical build
stamp. Clang/LLD 18.1.3 and GCC 13.3.0 are the actual local tools. The frozen
handoff reports LLVM 18.1.3/BPFv4 source emission; its objects are reused rather
than recompiled here. Evaluation manager/observers use BPFv3. The inherited
2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged.
No kernel, verifier/JIT, write-authority, registration or runtime-product
change and no whole-image batch. This remains partial native Linux.

[Runner](../cohort_run.py), [reader](../current_cohort_report.py),
[observer](cohort_spans.bpf.c). The loader/header/authority objects are frozen
from RT's archived inputs; only evaluation transport/counters are rebuilt.
Optional per-job counting and comma-separated observation names are generic
C++ evaluation controls. The entry-byte CSV names the loader's existing
binding_dump column. Historical cohort_report.py and its 267-entry CSVs are
preserved; the initial filename collision was corrected before extraction,
with no guest repeated. Extract with
`python3 experiments/eval/current_cohort_report.py --raw results/ev-eval-20261016-23`.
