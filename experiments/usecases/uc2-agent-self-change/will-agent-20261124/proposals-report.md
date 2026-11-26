# Every proposed kernel-function version in the agent loop (RQ7, RQ5)

The first table below is the historical initial13-version round. The current
25-row version/set inventory is [versions.csv](versions.csv); the separate five
allocator proposals remain in [pending-versions.json](pending-versions.json).
Latest1792/1793/1794 outcomes are in [case2-result.md](case2-result.md).

One row per initial-round version the agent wrote. `normal` is the ordinary verifier verdict of
the original/candidate pair; `site` is the item 19 verdict, recorded before any
execution. `ran` names the jobs that executed the version.

| Version | Target | Producer | Site job | Normal | Site | Ran | Task result | Decision |
|---|---|---|---|---|---|---|---|---|
| kernel-init-unroll4 | kernel_init_pages | 1452 | 1457 | rejected | rejected | not run | - | refused |
| filemap-retry-reset | filemap_get_entry | 1462 | 1465 | verified | rejected | not run | - | refused |
| atime-filter-order | atime_needs_update | 1481 | 1489 | rejected | rejected | not run | - | refused |
| stat-output-merge | vfs_getattr_nosec | 1482 | 1489 | rejected | rejected | not run | - | refused |
| clockevents-compact-fallback | clockevents_program_event | 1484 | 1489 | rejected | rejected | not run | - | refused |
| atime-filter-order-r2 | atime_needs_update | 1499 | 1503 | rejected | rejected | not run | - | refused |
| stat-output-merge-r2 | vfs_getattr_nosec | 1500 | 1503 | rejected | rejected | not run | - | refused |
| clockevents-compact-fallback-r2 | clockevents_program_event | 1501 | 1503 | rejected | rejected | not run | - | refused |
| filemap-retry-reset-r2 | filemap_get_entry | 1502 | 1503 | verified | rejected | not run | - | refused |
| atime-filter-order-r3 | atime_needs_update | 1506 | 1510 | verified | open | 1612,1614 | 0.074936191 (median of 5 pairs) | withdrawn_no_observed_task_gain |
| stat-output-merge-r3 | vfs_getattr_nosec | 1507 | 1510 | verified | open | 1527,1623,1624 | cohort medians -0.311 (1623) and +0.303 (1624) s | withdrawn_no_confirmed_task_gain |
| clockevents-compact-fallback-r3 | clockevents_program_event | 1508 | 1510 | verified | open | 1533 (one pair, both arms timed out at 600 s) | 2.156825134 (partial task window; nginx p99 855.35 ms on the candidate arm) | not_kept_incomplete_comparison |
| filemap-retry-reset-r3 | filemap_get_entry | 1509 | 1510 | verified | rejected | not run | - | refused |

## Counts

- versions proposed: 13
- ordinary verifier: rejected 7, verified 6
- item 19 site: open 3, rejected 10
- executed in a guest: 3 (atime-filter-order-r3: jobs 1612, 1614; stat-output-merge-r3: jobs 1527, 1623, 1624; clockevents-compact-fallback-r3: job 1533, one pair, both arms timed out at 600 s so its comparison is incomplete)
- kept: 0

## Time to the first kept gain

Unobserved. The three versions of this report that reached a guest were
withdrawn or left with an incomplete comparison, so the interval has no end; its
start is the first producer, 1452 (2026-11-24 20:16 UTC). Two later rounds add
five allocator candidates (one run, withdrawn on task time) and the W2 set (task
time measured once in job 1701, not kept because the keep rule needs a second
cohort), so the count of executed versions across all rounds is six and
`first_kept_gain_seconds` stays null.

## Limits

The site verdict is report-only (OPEN47): the decoded native body, the ordinary
acceptance of the original, and some unresolved memory paths are still open, so
a passing report admits a version to run without proving equivalence. Task
times come from alternating sequential pairs on a shared host whose arm-level
spread (sd 1.1-1.8 s) exceeds the paired medians (0.08-0.31 s). Services and
integrity checks (four byte phases, pg_amcheck) were 0 in every arm of both
executed versions.

Fifth cohort, USECASE (2026-11-26): target reach was recorded before each
source/build. Retained mixed-vCPU BUILD windows, not PID attribution, give
slab slowpath19/2 samples (libbpf/Linux), dentry lookup1/0 and qspin35/37.
Existing producer jobs1745/1747/1749 completed; item19 jobs1746/1748/1750
refused all three ordinary candidate bodies. Exact errors and original
controls are in next5-*-plan.json, site evidence and versions.csv. The slab
root additionally has no text binding on this frozen base. No candidate
was published or timed, so task/service/integrity deltas and time to first
kept gain remain unmeasured. Prepared dlookup/qspin cohorts were not run.

New idmap-inline-search proposal: producer1762 completed0 and binds the
reached map_id_range_up root. It expands the existing large-map comparison
logic in the C function so missing Native cmp_map_id is not imported; the
older1751/1752 failure remains separate. Replay1763 normally verified both
original and candidate; site candidate OPEN32/0 reported failures, no new
contract. Preparations1764/1765 passed on the fixed single-publication
runner. Only cohort1766 is submitted, actual execution/task/service/integrity
results and keep decision pending; first kept gain remains unobserved.

Latest ID-map correction (2026-11-26):1766 was stopped on the invalid inference
from registered run_cnt0;1773 failed under post-build-client-wait-silent-progress.
The authorized repaired full retry1794 is complete10/10,4/5 faster, median
paired delta-1.708308873s, withdrawn under the original all-five rule. No retry
for contention. Readahead1792 is withdrawn;1793 is incomplete, not rerun.
The hardware witnesses are1194/1/3 entries in one full build each, not
registered-counter absence or per-arm counts. Full checker/publication/task/
service/integrity outcomes and raw paths stay in versions.csv and the three
cohort reports; first_kept_gain_seconds remains null.

Lruvec follow-up (2026-11-26): original hardware witness1824 observed make
entry before the new C version. Producer1827 compiled lruvec-inline-state-wrapper,
then1828 normally rejected the candidate (-22 offset_bounds at74), with item19
also rejected and139 unresolved premises retained. The original verified/site
accepted control remains. Candidate publication, entry witness, task-time change,
service p99 and integrity are unmeasured; no trusted fallback or timing cohort.
Full evidence: [next6-lruvec](next6-lruvec/analysis.md). First kept gain remains
unobserved. Original1824 final service/restoration outcome is complete0, with task/ELF/
clientworker/5namedbytes/pg0 and verified1/pubrestore1/1/errors0. Its debug
metrics remain diagnostic, never a task-time gain.

2026-11-26 filename lookup: original Linux tools/lib/api entry1834 actually
hit make PID7858 before candidate source06c8bedfd0. Producer1835 compiled
success-first control flow, then1836 normal control rejected-13; verbose
capture is incomplete-28/truncated, terminal cause unknown. Item19 rejected
control/2pending. No candidate publication, timing, p99/integrity comparison
or trusted fallback. Original final services/restoration remain pending.
See next7-filename/analysis.md. First kept gain remains null.

1834 original filename diagnostic is now complete0: actual make7858 entry,
all16 task/ELF/clientworker/5namedbytes/pg/publication rc0, verified1/trusted0,
pubrestore1/1/errors0. Nginx32 request timeouts are retained; debug p99
nginx203.31/RedisSET62.399GET45.055/PG7208.23ms, debug build10.346144367s,
no gain or paired-control claim. Candidate1836 remains refused/unexecuted.
See next7-filename/original-witness-1834/result.json.

up_write post-decrement proposal: original1841 actual make7791 entry was
committed before source2d9ef12540. Producer1842 compiled different BPF code
(C-baseline1216B/candidate1224B; not a JIT/running-baseline size comparison).
1843 original ordinary verified0; candidate rejected-13 at59, R3 bitwise
operator |= on pointer prohibited; item19 rejected/91pending. No candidate
publication, entry, timing, p99/integrity comparison or trusted fallback.
Original1841 final services/restoration pending. See next8-rwsem/analysis.md.
First kept gain remains null; planned candidate witness/cohort withdrawn.

1841 up_write original full diagnostic is complete0: make7791 entry, all16
controller/build/ELF/clientworker/5namedbytes/pg/publication rc0, verified1,
publication/restoration1/1 and errors0; nginx errors0. Debug observations
stay in next8-rwsem/original-witness-1841/result.json/results.csv, without
paired control/gain claims. Candidate1843 stays refused/unexecuted; first
kept gain null. No unfinished1841 or repeated witness.

current_time queried-XOR proposal: original1847 actual make9252 JIT entry
was committed18ecccfd84 before C source9c7ca6591e. Producer1848 compiled
one bound target, C-baseline BPF176B/candidate168B (not JIT/time gain).
1850 original and candidate both ordinary verified0; candidate item19 OPEN8
with0failures retained, not full proof. Actual candidate entry shell1851
complete0/scope and single publisher reviewed; one candidate build hardware
diagnostic1852 submitted, no publication/entry or service/integrity result
claimed yet. Original1847 final services/restoration pending. No task-time
cohort submitted; first kept gain null. Plan: next9-time-plan.json.

1847 original current_time diagnostic is complete0: make9252 actual entry,
all16 task/ELF/clientworker/5namedbytes/pg/publication rc0, verified1/trusted0,
pubrestore1/1/errors0/nginxerrors0. Prewarm RCU stall at kernel_init_pages in
busybox is retained, without candidate attribution or exclusion/repeat.
Debug p99 nginx310.59/RedisSET57.183GET58.847/PG1842.057ms and build5.246021959s
are not controls or gains. Candidate1852 is now published verified1 with
actual make9724 JIT entry; final candidate services/integrity/restoration
pending. Both timed host preparations1853/1854 complete0, same scope/no
observer/control0candidate1outer and inner0; no timing submitted or gain.
Full results and entry evidence are in next9-time.
