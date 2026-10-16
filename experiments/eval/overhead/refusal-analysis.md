# Workload costs with the extra refusal-survival protocol

Ordinary native/compiled pairs reverse guest order, use the same image and
run the same added record operations. Across both policy versions and both
pairs, BusyBox costs 0.997–1.025x native, accounting 1.254–1.597x,
round-robin 0.910–1.081x and pipe 1.032–1.044x.
[Every ratio and sample count](refusal-ratios.csv), [all fixed jobs](refusal-workloads.csv).
These are mixed whole-command costs for 272 installed entries on a shared
host, with run-to-run variation. No stable isolated compiler penalty or
particular scheduling/cache cause is inferred. Counted arms remain separate.
The earlier 272-entry BusyBox 1.173–1.558x result remains in its
[native-oracle matrix](native-oracle-ratios.csv). Work history and chronology
differ while the hot compiled bodies are unchanged. This spread limits a
general claim of near-native cost.

The new result's purpose is application progress on the still-active code
after rejection. Failed-admission durations span 5.92–150.17 ms in these
six active attempts, including verifier/load and log handling. The transaction
is already open when admission is attempted; its whole latency includes this
control pause. The following 16,384-update batch is timed after rejection,
without a healthy switch in between. [Events](../usefulness/refusal-events.csv),
[post-refusal records](../usefulness/refusal-survivor-records.csv),
[admission/work order](../switching/refusal-work-order.csv).

No new per-call span is measured. Earlier current-body state-matched spans
retain their own warmed-observer scope and +10/0 ns median differences.
This run's entry counts establish execution, not nanosecond overhead.
The record stream retains one systematic sample per 64 transactions and an
exact maximum for each 64-transaction block. [Streams](refusal-streams.csv),
[sampled distributions](refusal-samples.csv). Those sample p99 values are not
whole-stream p99 values, and co-occurrence with a switch does not establish
a causal disruption bound.

Raw: `results/ev-eval-20261016-19/`. Six serial KVM guests use the same
retained Linux 7.1.8 #6 image, Clang/LLD 18.1.3, four vCPUs/2 GiB and actual
TSC readbacks. The controller is rebuilt from frozen EV16 runtime sources,
changing only the evaluation protocol; all 272 compiled bodies, manager,
counters and the C record worker are retained executed inputs. The original
and revised memory bodies are the complete-source EV16 outputs. The inherited
2,048-subprogram cap (upstream 256) and million-instruction limit are unchanged.
No verifier semantics, JIT, budget or authority change. This remains partial
native Linux, not a whole compiled subsystem or eBPF kernel.
