# Admission safety and resource recovery are different outcomes

Eight KVM boots pass 64 fixed jobs, 2,097 controller checks and
4,407 matching entry-byte observations. There are 3,390 accepted healthy copies;
five cold actual faulty replacements reject at a scalar-memory access.
These repeat one faulty body, not five mutations. The separate bare-address
probe is distinct; no faulty replacement executes and no new active-refusal
experiment is claimed. [Admissions](cohort-state-admissions.csv),
[all cohort admissions](cohort-state-cohort-admissions.csv),
[checks](cohort-state-checks.csv), [completions](cohort-state-completions.csv).

The admitted ordinary-memory proposal itself produces a functional resource
regression: retained extra VMAs cause ENOMEM under a lowered mapping limit.
Restoring all 339 native entries preserves the same process/data but does not
remove those VMAs or that failure. Ordinary protection pairs repair this known
layout and restore allocation, after which the original limit and arena are
released. The five native/unchanged-copy controls never fail at limit 37.
[All six phases](cohort-state-states.csv), [192 limit probes](cohort-state-pressure.csv).

All 48 COW children check 24 sampled page values before writing them, and
sampled parent values remain unchanged: 1,152 single-byte child stores on
distinct phase/page combinations, not an
independent post-store readback proof. All eight arenas are freed. The same
parent PID spans all six phases and each sweep. Parent execution is parked
during restoration, so this is no arbitrary-state rollback, concurrent-call
proof, complete memory/lifetime proof or security equivalence claim.
[Parent/child checks](cohort-state-cow.csv), [resource cost](../usefulness/cohort-state-resources.csv).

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
