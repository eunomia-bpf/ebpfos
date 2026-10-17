# Resizing data survives selected code, and faulty code never activates

All eight KVM boots pass 80 fixed jobs, 3,390 healthy admissions and
6,810 matching entry observations. The C client completes 69 full commands/
13,565,952 updates/1,656 fork/COW checks/4,140 access probes. All 8,832
created allocations are freed; no selected user page mapping or VmLck remains.
Surviving buffers retain all 32 shadow words through growth/shrink; each mode's
first address remains fixed over six stages, and corresponding checksums
match across commands. These are bounded data/access checks, not a lifetime
or security-equivalence proof. [Stages](../usefulness/resize-cases.csv),
[release](../usefulness/resize-cleanup.csv), [access probes](resize-access.csv).

Five cold and 30 active actual faulty replacement loads reject the same
scalar-memory defect; these are repeated attempts, not 35 mutations. The
separate bare scalar probe is distinct. No faulty replacement executes.
Active attempts return EACCES(-13), preserve resident entry/state and allow
a fresh full resize command before the next publication.
[Refusals](resize-refusals.csv), [diagnostics](resize-refusal-diagnostics.csv),
[checks](resize-checks.csv), [completion](resize-completions.csv).

The admitted policy still has resource tradeoffs. Returning to small pools
retains two extra VMAs; larger-pool timings with the guard inactive receive
no deferral-benefit credit. Default-locked stages have zero target calls.
The earlier [same-process ENOMEM after code rollback](cohort-state-analysis.md)
remains; fresh commands here do not establish arbitrary-state recovery,
functional proof of the source change or complete source-effect reversal.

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
