# Admission refusal does not publish a version change

Twenty-four attempts to load faulty real memory code while a valid compiled
body is active all refuse before publication. Admission-attempt wall time has
median 9.67 ms, range 7.17–40.94 ms; it includes userspace object/authority work,
libbpf and verifier diagnostic logging, not isolated
verifier time. Raw: `results/ev-eval-20261016-09/`.
[Refusals](../safety/resident-refusals.csv), [requests](resident-requests.csv),
[loads](resident-loads.csv), [heartbeat windows](resident-disruption.csv).

The active version and direct entry target remain unchanged. The controller
keeps the descriptor after rejection and does not ask the runtime to publish
an invalid program. This needs no rollback request; it differs from the
[earlier resource-triggered rollback](ready254-analysis.md), which restores
code but leaves existing VMAs.

Ordinary one-entry memory guests additionally complete twelve loaded switches
each: medians 8.73/7.90 ms, ranges 6.66–19.13/3.29–24.13 ms. Their background
BusyBox and memory work pass. Full-cohort counts also complete twelve switches,
but their source counters are active; those timings remain labeled separately
from ordinary evidence. The latest ordinary 254-entry medians stay
8.01/12.72 ms from the preceding experiment. No general disruption bound,
source-effect inverse, migration or physical retirement follows from these
scoped runs. Verifier/JIT rules and the inherited-cap image remain unchanged.
