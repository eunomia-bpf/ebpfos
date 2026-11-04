# Pool size limits the ordinary memory-policy benefit

The existing agent change to ordinary `mm/vma.c` is useful for a narrow
guarded-memory workload. Increasing the number of live allocations both reduces
selected-entry calls and eventually disables its map-count guard. This extends
the [full-source C proposal](single-user-merge.patch), with no new policy edit
or scheduler hook. The original and revised bodies are verified and switched at
the existing `is_mergeable_anon_vma` entry through normal Linux callers.

| Explicitly unlocked allocations | Original ns/update, two runs | Revised ns/update, two runs | Revised/original | Warm VMAs, original → revised |
|---:|---:|---:|---:|---:|
| 1 | 4,067 / 14,880 | 965 / 1,213 | 0.237 / 0.082x | 31 → 33 |
| 8 | 1,029 / 1,112 | 855 / 996 | 0.830 / 0.895x | 59 → 61 |
| 32 | 969 / 1,155 | 1,115 / 1,208 | 1.151 / 1.046x | 155 → 155 |
| 64 | 941 / 1,024 | 1,163 / 1,941 | 1.235 / 1.895x | 283 → 283 |

[All comparisons](pool-benefit.csv), [individual loops](pool-cases.csv),
[resource observations](pool-resources.csv). Each ordinary compiled run has
one sample per body/case; all outliers are retained. The one-allocation original
varies by 3.7x between runs. The large observed gain there is not a stable
speedup estimate. Eight allocations show 10.5–17.0% lower loop cost in these
two runs. At 32/64, the revised body is slower despite matching the original's
observed predicate returns. These regressions cannot be assigned a general
compiler or policy cost from two samples on this shared host.

Default locked allocations show revised/original 0.952–1.077x across all pool
sizes and zero timed predicate calls. Their VmLck is 4/32/128/256 KiB; explicit
unlock has 0. The latter calls public `sodium_munlock` before initialization,
retaining page protections and guards. It cannot establish faster default
allocations or security equivalence to locked memory. In counted fixed loops,
each compiled body has 32,768/4,096/1,024/512 calls at sizes 1/8/32/64.
Only revised sizes 1/8 return false; sizes 32/64 return true with post-call
map_count at least 128. [Actual paths and observer scope](../coverage/pool-analysis.md).

The C client uses unmodified libsodium 1.0.18. Each case allocates a pool of
256-byte buffers, performs an all-buffer fork/COW warm-up, then rotates 16,384
updates across the pool. An update makes one buffer writable, updates 32 data
and shadow words, and makes it inaccessible. A second all-buffer COW check,
data checks and first/last-buffer permission/guard probes follow the timer.
Every allocation is then freed. Allocation, fork, probes and free are outside
the loop timer. Unlike the earlier one-allocation experiment, fork/COW work
is outside timing here; differences between experiments do not isolate pool size.
This is a custom C client of a real library, not complete application throughput.

All six KVM guests pass 60 fixed jobs, 2,752,512 updates in 168 case loops,
336 COW checks and 882 access-fault probes. All 4,410 allocations are freed,
with no selected user-page mapping and VmLck 0 afterward. Extra VMAs at small
sizes remain a resource cost until normal library free. This is bounded
data/access continuity, not a lifetime proof or general state inverse; the
earlier ENOMEM after code rollback remains. [Safety](../safety/pool-analysis.md).

Raw: `results/ev-eval-20261016-27/`. [Exact setup and limits](../overhead/pool-analysis.md),
[runner](../pool_run.py), [reader](../pool_report.py), [C client](sodium_pool.c).
