# Publication of all 281 entries under load

Four compiled guests make 48 loaded publication requests: four initial
native-to-compiled publications and 44 retargets between independently loaded
copies of unchanged source. Ordinary retarget medians are 34.031/18.515 ms;
counted/observed medians are 37.712/37.755 ms, with 11 changes per median.
Initial-publication durations are separate. [Classification](current-cohort-summary.csv),
[every request](current-cohort-requests.csv), [cold loads](current-cohort-loads.csv).
Cold load times include ELF/BTF handling, verification, JIT and loader work;
publication durations include transport and kernel grace waits. Neither is
an isolated verifier or stopped-CPU duration.

BusyBox runs concurrently with the 12 loaded requests in each compiled guest.
A heartbeat measures gaps overlapping and outside request intervals;
[all distributions](current-cohort-disruption.csv) retain counts and maxima.
The later fixed jobs do not overlap publication. Temporal overlap and a
finite application pass do not establish a causal disruption bound.

Every stale update refuses with ESTALE and leaves version 2 selected. After
forced workload failure, native restoration matches every original entry
prefix and BusyBox succeeds. All 2,248 entry-byte observations pass.
[Safety scope](../safety/current-cohort-analysis.md). Code/state layouts stay
in place; old graphs remain retained for suspended frames. Whole-call epoch
consistency, physical reclamation, effect undo and layout migration are not
established. Existing internal compiled calls retain bindings until callers
are re-emitted. There is no new policy or usefulness gain in these same-body
retargets; earlier ordinary-memory results retain their separate scope.

Raw: `results/ev-eval-20261016-23/`, eight real KVM guests.
[Exact image, tools and method](../overhead/current-cohort-analysis.md).
