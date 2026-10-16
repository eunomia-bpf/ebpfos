# Ordinary memory costs and source-call observations

Raw: `results/ev-eval-20261016-07/`. [All fixed workloads](budget-workloads.csv),
[native ratios](budget-ratios.csv), [call spans and exclusions](budget-call-spans.csv).
Three ordinary one-entry memory guest pairs measure the unchanged function
against separate native Linux and the policy revision against unchanged
compiled code. Their protection-loop medians are native 2.10–2.15 µs,
unchanged compiled 2.21–2.29 µs and revised 0.881–0.890 µs per pair.
The revised algorithm does different merge work; its gain is not a compiler
speedup. An identical-code control differs by +2.2%.

A separate observed pair samples 2,048 completed source spans per version
across each run: native median/p99 90/130 ns; unchanged compiled 100/160 ns;
revised compiled 110/160 ns. Completed-call sampling omits millions of spans;
198/118/101 spans fail the scheduling-epoch/clock check and receive no
completed span. This raw `switched` counter groups a changed task context-switch
count, an epoch read failure or a backwards timestamp; it does not count live
code updates.
No unpaired, migrated or lost-entry exclusions occur. Source states are
unpaired across guests, and the decision differs in revised code. These
instrumented spans include observer cost and cannot establish a pure
instruction-cost delta. Ordinary workload measurements exclude these observers.

The 230-entry cohort additionally runs ordinary native/compiled BusyBox,
RR workers, syscall/pipe and accounting benchmarks, with both compiled copies
containing identical code. The two copies' compiled/native ratios are BusyBox 0.993/0.984,
syscalls/pipe 1.008/1.022, RR workers 1.196/1.409 and accounting 1.361/1.769.
Each compiled copy has four samples against eight native samples. The large
accounting and worker variation remains unresolved; one guest pair is not a
causal overhead estimate or a general speedup. Counted coverage arms are
labeled separately. No full-kernel
or pristine upstream-budget overhead claim follows; the same borrowed image
and TSC clock are used throughout. See [policy tradeoffs](../usefulness/budget-analysis.md).
