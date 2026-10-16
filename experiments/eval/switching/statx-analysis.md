# Switching one filesystem entry during ordinary work

Four compiled KVM guests make 48 loaded publication requests: four initial
native-to-compiled publications and 44 retargets between two independently
loaded copies of the same filesystem body. Ordinary retarget medians are
14.170 and 14.069 ms (11 requests each); observed medians are 12.192 and
12.836 ms. These are complete cold request durations, not the duration for
which CPUs stop. [All requests](statx-requests.csv),
[separated summary](statx-summary.csv), [load times](statx-loads.csv).

Concurrent statx/BusyBox work completes while these requests run. A heartbeat
records gaps overlapping and outside request intervals;
[all distributions](statx-disruption.csv) retain maxima and sample counts.
Temporal overlap does not isolate a causal disruption bound, and the later
fixed statx loops do not overlap publication. The two copies have unchanged
logic; this does not demonstrate an agent's new filesystem policy.

Each compiled guest also rejects a stale update, observes a forced sleeping
workload failure, restores native code and passes BusyBox after restoration.
All eight recorded entry-byte comparisons match. Published graphs remain
retained for suspended frames. Old-frame drain, physical retirement, layout
migration and a general state inverse remain open; the prior memory ENOMEM
after code rollback remains a counterexample to undoing state by restoring
code. [Safety outcomes](../safety/statx-analysis.md).

Raw: `results/ev-eval-20261016-21/`, eight real KVM guests.
[Exact image, tool identities and scope](../overhead/statx-analysis.md).
No runtime, publication algorithm, verifier, budget or kernel-body change.
