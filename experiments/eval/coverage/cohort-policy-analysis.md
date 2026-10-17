# Full installed cohort, selected memory execution counts

Eight KVM boots pass 80 fixed jobs with 339 entries installed together in every
compiled boot. Each opens one 339-entry journal. There are 3,390 accepted healthy
copies and 6,810 matching entry observations. These establish admission and
bindings, not execution of every installed function.
[All healthy copies](../safety/cohort-policy-cohort-admissions.csv),
[entry observations by function/version](../safety/cohort-policy-entry-summary.csv).

Only the memory predicate has removable entry/return counters in two separate
boots; the other 338 functions are deliberately uninstrumented in this step.
There are 492,000 native and 1,804,000 compiled entry/return observations across
phases, with no decode errors or observer recursion misses. Counted fixed
unlocked one-worker windows record 65,600 native calls versus 32,800 in each
compiled version. Four-worker windows record 262,400 native versus 131,200 in
each version, on CPUs 0/1/2/3. Original/native returns are true; revised returns
are false. All decoded calls have one mm user and map_count<128. These are
post-call snapshots, not ownership/lifetime proofs or direct headroom/anon_vma
measurements. C Boolean returns use their low eight bits.
[Case coverage](cohort-policy-cases.csv), [decoded returns](cohort-policy-decisions.csv),
[totals](cohort-policy-totals.csv), [misses](cohort-policy-misses.csv).

Default-locked cases have zero selected-predicate hits. Fresh independent
exec processes, one/four workers and pinned CPU checks remain explicit.
Only named measured workers enter these counters. Neither zero uninstrumented
entries nor the earlier 147-entry result should be treated as this experiment's
whole-cohort execution count. [EV38's separate all-entry coverage](linked-coverage-analysis.md).
All 338 other source/authority pairs remain byte-identical; this controls the
policy comparison but does not make any module complete.

The executed runner is retained as `executed-runner.py.gz`. Two report-input
tables were captured afterward from the unchanged artifacts and manifests;
the reproduction runner emits them before launching guests. Replaying its
exact table statements reproduces both tables byte for byte; no guest was rerun.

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
