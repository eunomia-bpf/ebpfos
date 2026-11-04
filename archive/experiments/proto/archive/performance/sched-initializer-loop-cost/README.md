# Fixed scheduler initialization loops in the linked object

Question: how much of the previously untimed queue initializer's cost is loop
and address calculation, and does unrolling it preserve admission of RT's
whole linked scheduler object?

Setup: five new bodies from completed WK `215253Z`, first in RT's121-original
object, then in its exact current137-original object. Separate native/compiled
KVM guests use the same native image, inputs, TSC and direct patched calls.
The current object retains all137 originals,18 support functions and372
source-write declarations. Every function checks normally; limits unchanged.

Current137 results, median of three copy medians across sixteen input labels,
ns/source call in32-call windows:

| Body | Native | Original compiled | Fully unrolled |
|---|---:|---:|---:|
| `init_rt_rq` | 232.19 | 268.60 | **242.04** |
| `init_dl_rq` | 15.00 | 15.63 | 15.63 |
| `cpu_in_idle` | 2.81 | 4.06 | 4.38 |
| `in_sched_functions` | 3.44 | 5.63 | 5.63 |
| `cpufreq_remove_update_util_hook` | 2.81 | 5.31 | 5.31 |

Result: unrolling the exact100 iterations saves26.56 ns in the initializer's
aggregate median, leaving9.84 ns /4.2% over native. It preserves all100 ordered
queue initializations/bit clears and the final delimiter bit. There are no
native calls, spills or saved continuation state in this body. JIT code grows
202→4,250 B; processed instructions fall18,001→17,199 for the complete object.
Earlier121-object controls show four-iteration unrolling saves about15.6 ns
for only130 B more code. Inlining the deadline initializer's callee removes a
call but gives no reliable gain; its three moved source stores must be
declared for the caller before verification.

What it teaches: this gap is ordinary loop/address code generation. Bit clears
are actual `btr` instructions, not repeated native boundary calls. Both native
and compiled bodies still do substantial work. Full unrolling trades4 KiB for
another~10 ns beyond four-iteration groups; the tests do not choose a universal
code-size policy or establish a BusyBox speedup.

Eight KVM guests: **38 complete admissions, one correctly refused inline form,
601,600 matching recorded windows /6,752,000 timed calls**. The current137
comparison contributes1,519,200 recorded timed calls against its separate
native oracle; an earlier equivalent re-emission remains a diagnostic cohort.
One clock pair brackets each1/32-call window; its cost is not subtracted.
[Individual and batch tails](current137-latency.csv),
[current summary](current137-summary.csv), [analysis](analysis.md),
[U/V/P/RT handoff](handoff.md), [reproduction](reproduce.md).

RT separately [publishes135 entries together](../../../../../../experiments/rt-live/cohort-analysis.md)
with one journal and BusyBox rollback. This diagnostic adds zero real entries.
Historical controlled timings cover107/137 names;30 remain untimed, and132
are not retimed here. None of these five was observed by RT's workload.
Raw: `results/proto-sched-initializer-loop-cost-20261015-01/`.

Finished raw output was removed after the measurement commit was pushed;
[retirement record](cleanup.md) retains the path, byte count and reader check.
