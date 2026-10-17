# Resource recovery has separate workload evidence, without a new cost study

Eight KVM boots pass 64 fixed BusyBox, round-robin, pipe/syscall and accounting
jobs. Complete outputs match across native, unchanged compiled copies and the
memory-policy cohort. Six ordinary boots reverse native/copies/policy guest
order; two separate boots count only the retained-state parent.
[All jobs](cohort-state-jobs.csv), [load durations](cohort-state-loads.csv).

The new C program measures mapping-resource behavior in one retained address
space. Its phase timestamps include file I/O, allocation probes and fork/COW
work; they are not pure kernel-call latency or throughput. No new per-call,
switch-cost comparison or application speedup is claimed. The 339-entry
request timestamps remain raw/extracted to identify the actual actions, not
as a new timing study. Earlier [ordinary workload benefit](../usefulness/cohort-policy-analysis.md)
and [per-call spans on the earlier image](catalog-call-analysis.md) retain
those separate scopes and all controls/outliers.

All 3,390 healthy loads use the same unchanged runtime primitive/log setting.
Root JIT size and verifier processed counts are recorded in
[admissions](../safety/cohort-state-cohort-admissions.csv); neither is an
execution count or a cost estimate. No diagnostic probe overhead is subtracted.

Raw: `results/ev-eval-20261017-40/`. [Runner](../cohort_state_run.py),
[reader](../cohort_state_report.py), [C client](../safety/cohort_state.c).
Linux 7.1.8 build 6 on the retained context8459 image, four vCPUs/2 GiB;
boot SHA256 `9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`.
Actual clock readbacks stay TSC; no separate cross-CPU clock proof.
EV39's controller, manager, all 339 original/revised objects, authority tables,
entry locations and faulty object are reused unchanged. The controller was
built with Clang/LLVM 18.1.3; the new C client uses GCC 13.3.0, the counter
Clang 18.1.3/BPF v3 at capacity 339; policy bodies remain BPF v4 from the
previous full-C proposal. Healthy loads use stock log level 1; negative
control logs use level 2. The inherited 2,048-subprogram ceiling differs from
upstream 256; no verifier budget or semantics changes in this experiment.
The remaining Linux code runs native under the declared boundary. The first
host build named the prior client filename and failed before any guest;
its source/command/stderr are retained separately. Correcting the filename
starts the eight successful boots. [Setup diagnostic](../safety/cohort-state-setup.csv).
