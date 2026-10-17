# Retained-state execution with 339 functions installed

Eight KVM boots pass 64 fixed jobs. Each compiled boot installs the same
339 entries together; all 3,390 healthy copies admit. All 4,407 entry-byte
observations match, including every restored entry after resource failure.
This is installed/admitted coverage, not proof that all entries execute.
[All admissions](../safety/cohort-state-cohort-admissions.csv),
[entry summaries](../safety/cohort-state-entries.csv).

Only the selected ordinary-memory entry has removable counters, in one
native and one revised-policy boot. The other 338 functions are unobserved
here; EV38's [all-entry coverage](linked-coverage-analysis.md) stays separate.
The counter filters the exact `ev-state` parent name and excludes COW children.
All 32 counted parent entries and their CPU/phase/version cells stay in
[the extract](cohort-state-hits.csv); [observer skips](cohort-state-misses.csv)
are zero. These counts do not measure return decisions, full call lifetimes,
all CPUs or child execution. Parent lifetime and data continuity use the
[application checks](../safety/cohort-state-cow.csv), not entry counts.

Native/unchanged-copy controls and revised-policy boots use one live process,
one 40-page arena and eight three-page regions through pressure, code action,
ordinary protection repair, limit restoration and release. No whole subsystem
is claimed complete; source/workload denominators retain their earlier scope.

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
