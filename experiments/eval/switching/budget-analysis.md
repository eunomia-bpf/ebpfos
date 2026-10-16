# Switching 230 entries and the revised memory policy

Raw: `results/ev-eval-20261016-07/`. [Requests](budget-requests.csv),
[loads](budget-loads.csv), [heartbeat disruption](budget-disruption.csv).
The ordinary 230-entry compiled guest completes twelve loaded switches under
BusyBox and periodic-task load: median 9.47 ms, range 2.51–29.86 ms. Both
versions contain identical code. Its 460 libbpf loads have median 6.96 ms,
p99 69.47 ms and maximum 397.64 ms. Load time includes symbol binding,
verification/JIT and diagnostic output, not isolated verifier work. Switch
time includes request publication, kernel update and response readback.

Thirty-nine heartbeat intervals overlap switches: median 4.00 ms and
p99/maximum 15.87 ms. Outside switches, compiled p99 is 12.00 ms and maximum
43.38 ms; separate native p99 is 12.03 ms and maximum 53.53 ms. The requested
period is 1 ms, but observed medians are approximately 4 ms. Shared-host load,
small overlapping samples and independent guests prevent a causal bound on
switch disruption. All concurrent and recovery workloads complete.

The one-entry revised memory policy also completes twelve switches in each
of three ordinary guests, with medians 2.98, 4.25 and 3.02 ms. Counted and
source-observed arms remain separately labeled and receive no ordinary-cost
credit. Stale updates and forced workload failure preserve/restore bindings.
These tests retain old code and do not demonstrate general stack draining,
physical code retirement, layout migration or undo of source side effects.
The inherited image and its 2,048-subprogram cap remain unchanged.
