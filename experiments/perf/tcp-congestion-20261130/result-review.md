# Independent TCP result review, 2026-11-30

Fresh reviewer tcp_result_review independently recomputed all12 rows from
retained request timestamps: counts, rates and p99 match results-3017.csv.

| Requested phase | nginx RPS/p99 ms | Redis combined ops/s/p99 ms |
|---|---:|---:|
| image | 19.466666667 / 719.396532 | 113.8 / 108.346433 |
| requested upstream | 19.8 / 435.701306 | 118.4 / 73.291100 |
| restored | 19.728074661 / 413.902747 | 118.868314723 / 71.770668 |

CUBIC loaded6trusted/0verified; operations population-22, linked/restored0,
no callback witness hit. HTTP continuity errors0. Redis WAIT errors4;
512 checked keys include256 writer mismatches. Errors are lifetime counts,
not per-window attribution. These phases do not establish algorithm
replacement. BBR load-only:9trusted/0verified, controller1, same population
-22 and linked/restored0. No BBR execution or performance result.

Exact packaging defect: CUBIC0/6 and BBR0/9 objects contain operations maps.
Adding TSV bindings did not emit .maps/__ops_*; image_link.c:535-550 therefore
never prepares root/fd, then :566 queries slot with root0 -> EINVAL. Use
existing full component packager/image_source.compile_components, preserving
all failed rows. No new kernel hook or verifier change is required.

Measurement drain10526422.783140052 precedes witness arming10526422.974984005;
stopped-CPU observation did not delay primary requests. Run has all timing
rows but failed publication/correctness; tested algorithm-benefit hypothesis
is inconclusive. This supplies dependency/diagnostic evidence, not performance
superiority. Next: repair the named packaging defect and targeted load first.
