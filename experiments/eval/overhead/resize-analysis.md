# Dynamic-pool workload costs and native controls

Eight KVM boots pass 80 matching fixed jobs. Ordinary native/unchanged-copy/
policy triples reverse guest and original/revised slot order; observer boots
stay separate. Whole-command original/native ranges are:

| Workload | Original/native range |
|---|---:|
| busybox | 1.011–1.183 |
| rr-workers | 1.119–1.746 |
| syscalls-pipe | 0.940–1.081 |
| cpu-accounting | 1.357–2.109 |
| guarded-resize | 0.989–1.089 |

[All ratios](resize-job-ratios.csv), [whole commands](resize-workloads.csv).
The complete resize command includes locked/unlocked stages, resizing,
allocation, validation and release. Its duration is not a kernel-call price.
The [usefulness analysis](../usefulness/resize-analysis.md) retains all fixed
stage costs and copy controls. One-buffer loop reductions of 62.2–66.9% are
conditional; no deferral gain is credited to zero-hit locked cases or high-map
true-return stages despite their timing differences.

Unlike EV39, fork/COW is outside the timed loops. Cross-experiment differences
do not isolate growth or the compiler. Only one parent executes at a time;
this does not extend the earlier four-worker result. No new per-call span or
caller-to-caller price is measured. Earlier [per-call spans](catalog-call-analysis.md)
retain their different-image/probe-warmed scope. No observer-cost subtraction,
general application speedup or confidence interval is claimed.

Raw: `results/ev-eval-20261017-41/`. [Runner](../resize_run.py),
[reader](../resize_report.py), [C client](../usefulness/sodium_resize.c),
[counter](../coverage/resize_hits.bpf.c).
Linux 7.1.8 build 6, four vCPUs/2 GiB, retained context8459 image SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`.
Actual clock readbacks stay TSC; no separate cross-CPU clock proof.
EV39's 339-entry controller/manager, all source objects, write-authority tables,
entry locations and faulty body are unchanged. The original/revised memory
bodies came from the earlier complete-C translation-unit build, emitted BPF v4;
no policy or IR rewrite occurs here. The controller was built by Clang/LLVM
18.1.3; the new client uses GCC 13.3.0 and the counter Clang 18.1.3/BPF v3.
Unmodified libsodium 1.0.18-1ubuntu0.24.04.1 is reused; its prebuilt compiler
is unknown. Healthy logs use stock level 1, negative controls level 2.
The inherited 2,048-subprogram ceiling differs from upstream 256; this run
changes no verifier semantics/budget, product runtime, kernel, JIT or authority.
Other Linux code remains native under the declared boundary. No scheduler
policy or whole-image batch. No build or guest failure precedes these eight boots.
