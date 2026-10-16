# Four persistent callers execute the selected memory entry during updates

Nine real KVM guests keep four independent exec-started workers alive from an
explicit GO until STOP after native restoration. All 192 actual trial requests
(96 retargets, 96 unchanged selections) occur within all four worker stream
lifetimes and intersect recorded update blocks. In 149 requests, update blocks
on every worker CPU intersect; the others intersect a subset. A live worker
may instead be copying data, validating it, doing COW or writing its report.
These intervals do not establish that a particular kernel call straddled publication.
[Request/lifetime/block intersections](../switching/stream-requests.csv).

Separate counted native and compiled guests observe the selected
`is_mergeable_anon_vma` entry on CPUs 0/1/2/3. Native records 419,518 entries
and matching exits; compiled bodies record 2,798,158. All observed native/original
returns are true and revised returns false, with post-call one-mm-user and
map-count-below-128 snapshots. Decode errors and reported recursion misses are
zero. The default locked counted control records zero target entries.
[CPU hits](stream-hits.csv), [returns/field regimes](stream-decisions.csv),
[totals](stream-totals.csv), [misses](stream-misses.csv).

The counter covers named stream workers, including validation and parent COW
calls. Warm-up, final free and differently named children are excluded. Compiled
observers do not follow subsequent native execution after restoration, so their
silence there is not unused-path evidence. Field snapshots do not prove source
inputs, ownership or lifetime. Only one ordinary memory entry is selected;
other kernel code remains native under the open boundary. This adds neither
whole-subsystem coverage nor per-process code selection. The newer separate
[RT frontier](../../rt-live/admitted-refresh-analysis.md) installs 282 functions
on a different catalog image; this run does not refresh that cohort's hit counts.

Raw: `results/ev-eval-20261016-33/`. One early host extraction stopped because
the sixth guest had not finished exporting; its script/receipt remain and no
guest reran. [Preparation extract](stream-preparation.csv).
[Setup](../overhead/stream-analysis.md), [runner](../stream_run.py), [reader](../stream_report.py).
