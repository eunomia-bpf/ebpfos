# Fresh memory-function spans and ordinary workload costs

Two observed native/compiled pairs reverse guest and original/revised order.
Original/native comparisons match client configuration, direction, return and
CPU. Each cell retains 2,048 reservoir samples:

| Workers / direction | Native median ns | Original median ns | Difference ns | Native p99 ns | Original p99 ns |
|---|---:|---:|---:|---:|---:|
| 1 / previous | 30 | 40 | 10 | 40–50 | 50 |
| 1 / next | 30 | 30 | 0 | 30–31 | 40 |
| 4, CPUs 0–3 / previous | 30 | 40 | 10 | 50–70 | 70–110 |
| 4, CPUs 0–3 / next | 30 | 30 | 0 | 30–40 | 40–50 |

[All comparisons](catalog-call-comparisons.csv), [all cells/maxima](catalog-call-spans.csv).
Revised false-return medians are 50 ns. They are a changed
policy and are not used as compiler-overhead comparisons against native true
returns. The workload benefit therefore does not mean a faster predicate.

Input reads warm fields before the entry timestamp. Spans bracket observer
timestamps; they do not isolate the complete call path from the caller,
including every binding/prologue/epilogue cost. Tracing remains in the measured
path. Most durations have roughly 10 ns steps. Context-switched calls are
excluded, so sampled p99s/maxima do not bound interrupted calls or whole-run
latency. Equal medians do not prove zero production overhead. No probe cost
is subtracted. Revised unlocked measured batches cost 1.663–1.814x
their ordinary counterparts, with boot/history/host variation unisolated.
[Whole-command observation comparison](catalog-call-observer-cost.csv),
[case comparison](catalog-call-case-observer-cost.csv).

Four separate ordinary boots supply BusyBox 0.932–1.002x,
workers 0.723–0.980x, pipe/syscalls 0.959–1.024x,
and accounting 0.974–1.018x native whole-command costs.
Whole guarded-memory commands span 0.183–1.091x.
[All 80 jobs](catalog-call-workloads.csv), [ratios](catalog-call-job-ratios.csv).
These are one-entry workloads, not an all-kernel compiler tax.

The image is Linux 7.1.8 #6, SHA256
`1f87687bce82d890bce59c55df9bc8243787feeb0c98cd20ff8224f76d4ecbd1`, four vCPUs/2 GiB, actual before/after TSC readbacks;
there is no separate cross-CPU clock proof. Current-image original/revised and
correctly relocated faulty objects come unchanged from EV35; body target BPFv4.
Original/revised roots report 508/720 JIT bytes and 220/279 processed instructions.
Clang 18.1.3 builds C++ evaluation transport and BPFv3 manager/observer; GCC 13.3.0
rebuilds the unchanged C client. The RT archive's loader/header and the matching
authority objects stay together. Libsodium 1.0.18-1ubuntu0.24.04.1 is unchanged;
its prebuilt compiler is unknown. Sources, dependencies and commands remain.
The inherited 2,048-subprogram cap differs from upstream 256; the million limit
and verifier semantics remain. No kernel/product-runtime/verifier/JIT,
authority, budget or source-policy change; no whole-image batch.
Raw: `results/ev-eval-20261016-36/`. [Runner](../catalog_call_run.py), [reader](../catalog_call_report.py).
