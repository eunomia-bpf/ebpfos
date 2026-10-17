# Restoring all 339 entries leaves the live application's mapping state

All three revised-policy boots encounter ENOMEM at mapping limit 37. The
existing controller responds by restoring every one of the 339 native entries;
all entry-byte observations match. The same parent remains alive and parked
at the report boundary during restoration. Its next allocation still returns
ENOMEM with 33 arena/45 total `/proc/self/maps` lines, exactly as before the
code action. Ordinary protection calls then return 17/29 lines and successful
allocation under that same limit. [Requests](cohort-state-requests.csv),
[states](../safety/cohort-state-states.csv), [entries](../safety/cohort-state-entries.csv).

Eight limit probes in each of the pressure/after-code/source-repair phases
leave the mapping counts unchanged and restore the active pressure limit
before the parent reports. The reported resource failure is therefore not a
leftover sweep limit. Data and fork/COW checks pass throughout. This is
current retained state, not a reset to the initial mapping snapshot.

The earlier 12 loaded selections per compiled boot run with ordinary BusyBox
work. The retained-state parent is created afterward: this run establishes
no in-flight parent-call overlap or whole-call epoch. Sleeping-workload
termination triggers a separate restoration control. Full effect inverses,
old-frame drain/reclamation and general layout migration remain open.
Heartbeat samples remain in [the extract](cohort-state-heartbeats.csv), without
a new disruption attribution or latency claim.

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
