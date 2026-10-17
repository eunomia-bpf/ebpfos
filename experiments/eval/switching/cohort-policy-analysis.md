# Full-set publication with real workload intersections

Five compiled boots each switch all 339 entries together. Their 60 loaded
requests contain five initial activations and 55 retargets. Twenty-six requests
intersect measured worker loops and 17 intersect warm-up; these sets can
overlap. Others have no demonstrated measured-loop intersection. No claim
that every publication interrupted a memory call is made.
[Intersections](cohort-policy-overlap.csv), [all requests](cohort-policy-requests.csv).

Ordinary retarget medians range 10.028–19.230 ms across the four compiled boots;
individual ordinary retargets reach 31.707 ms. These include userspace transport,
manager execution and publication/grace work, not isolated patch-write cost.
The counter boot has its own samples. Workload and native-oracle/history/
host variation are not isolated by these request durations.

All 6,810 entry observations match. After a deliberately terminated sleeping
workload, all 339 native entries restore in each compiled boot, followed by
819,200 measured updates across fresh worker groups. This is fresh-work
recovery, not retained-state undo. Post-refusal work is also separated from
later publications;4,915,200 measured updates complete before the next
publication after 30 actual candidate refusals.
[Refusal/work ordering](cohort-policy-refusal-work-order.csv),
[entry summaries](../safety/cohort-policy-entry-summary.csv).

All heartbeat tails remain, including the largest 37.610825 ms gap in the
native-counted boot, which publishes no compiled set. This is not attributed
to switching. No whole-call epoch, old-frame drain/reclamation, general source-
effect inverse or layout migration is established. [Heartbeat](cohort-policy-heartbeat.csv).

Raw: `results/ev-eval-20261017-39/`. [Runner](../cohort_policy_run.py),
[reader](../cohort_policy_report.py), [C++ evaluation control](../cohort_policy_control.cpp).
Linux 7.1.8 build 6, four vCPUs/2 GiB, context8459 boot SHA256
`9fee8d4a292ca8470fcab2b457ee99ba1284dcf529291308cddbedd06c4e8b8d`;
actual before/after TSC readbacks, no separate cross-CPU clock proof.
Clang/LLVM 18.1.3, BPF v4 bodies/BPF v3 manager/counter; GCC 13.3.0 C client.
Libsodium 1.0.18-1ubuntu0.24.04.1 is unchanged; its prebuilt compiler is unknown.
The C++ image/field tools report zero descriptor/GEP/materialized-instruction
changes; all three newly emitted objects/field tables equal EV35's bytes.
Native entry sites are freshly prepared for this ELF. The existing full-C
proposal is reused, not newly compiled or inserted into IR here.
Healthy loads use the unchanged RT loading primitive at stock log level 1;
actual negative-control logs stay at default level 2. No proof budget changes.
The inherited 2,048-subprogram ceiling differs from upstream 256; the million
instruction budget and verifier semantics are unchanged. Other Linux code
stays native under the declared boundary. No kernel/product-runtime/verifier/
JIT/authority or source-policy change; no scheduler policy or whole-image batch.
