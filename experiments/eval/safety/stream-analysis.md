# Refusal and native restoration preserve the same running allocations

Nine KVM guests pass 72 fixed BusyBox/simple jobs. Their 36 worker processes
retain one allocation each across the complete stream: 13,122,688 updates plus
147,456 warm-up updates, 12,976 fork/COW checks and 216 protection/guard probes.
Every 64-update block validates the data against a shadow; every COW child leaves
parent data intact. All probes receive SIGSEGV. All 36 allocations are freed,
with selected user pages unmapped and VmLck zero afterward. No blocks are lost
or duplicated in each worker's sequence. [Guest completions](stream-completions.csv),
[checks](stream-checks.csv), [states/identity](../usefulness/stream-workers.csv),
[all fault probes](stream-access.csv). These are finite application checks.

Each of six compiled guests makes two actual faulty-body admission attempts
while workers continue: 12 active EACCES refusals for `R1 invalid mem access
'scalar'`, after 9 processed instructions. There are no new cold refusal tests.
Healthy code remains selected and all 222 entry-byte checks match. The first
attempt in each guest takes 596–847 ms and the second 11.9–27.8 ms, measured
around the full load helper, including preparation/admission/log writing;
these are not isolated verifier times. [Admissions](stream-admissions.csv),
[all refusal times and resident state](stream-refusals.csv).

The same processes complete at least 396,928 updates wholly within recorded
post-refusal windows before any next retarget. Every individual worker/window
has at least 576 completed updates. The counted unlocked resident receives
9,028 original and 131,920 revised entries in its two counter windows;
inactive-copy deltas are zero. The locked control has zero target entries.
Counter reads enclose the window and are not atomic simultaneous CPU snapshots.
[Per-worker completion lower bounds](stream-refusal-work.csv).

Stale selections fail with ESTALE. Six live native-restoration requests preserve
the same PIDs, pointers and shadow-data sequence, with at least 459,200 completed
updates afterward; native controls separately add 72,768. No fresh allocation
substitutes for the retained state. [After-restoration work](stream-restored-work.csv).
Restoration is explicitly requested, not automatic recovery from an executing
faulty body. No faulty body executes. Normal free, data equality and a one-user
field snapshot do not establish whole-kernel security, lifetime/ownership,
physical reclamation or reversal of old effects. Earlier
[ENOMEM after code rollback](../usefulness/single-user-analysis.md) remains.
Raw: `results/ev-eval-20261016-33/`. [Setup](../overhead/stream-analysis.md).
