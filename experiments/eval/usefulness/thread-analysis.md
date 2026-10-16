# Concurrency limits the ordinary memory-policy benefit

Two independent ordinary native/compiled KVM pairs run1,4,16 and32 threads
protecting separate anonymous regions in the same address space. Workers
are pinned across the guest's four CPUs. Each performs200 read/write
protection pairs and checks three data bytes after every pair. The existing
agent policy is verified and switched at is_mergeable_anon_vma's original
Linux entry, without a scheduler or extension hook. Raw:
`results/ev-eval-20261016-11/threads-bounded/`.
[All128 cases](thread-samples.csv), [paired summaries](thread-benefit.csv).

The table reports revised/unchanged compiled median elapsed time per
completed pair, aggregated over all workers. It is throughput cost, not
individual syscall latency:

| Workers | First pair | Second pair | Arena VMAs unchanged →revised |
|---|---:|---:|---:|
| 1 | 0.471x | 0.414x | 3 →5 |
| 4 | 0.494x | 1.039x | 9 →17 |
| 16 | 0.970x | 0.749x | 33 →65 |
| 32 | 0.917x | 1.014x | 65 →65 |

Each repeat has eight native and four samples per compiled version per case.
The one-worker benefit repeats at52.9–58.6%, but the four-worker ranking
reverses and32 workers show no consistent gain. Native/unchanged/revised
absolute times remain in the CSV. No general concurrent-workload improvement
is inferred from two guest pairs and small samples on a shared host.

Map counts are taken while workers remain alive at a barrier. Revised total
VMAs are17→19,28→36,76→108 and141→141; unchanged counts stay17,28,76 and141.
The32-worker starting count exceeds the policy's128-VMA threshold, consistent
with its fallback to original merge decisions. Before/after counts are not
a trace proving every intermediate call's guard result. All data checks
pass, all arenas unmap, and339,200 pairs complete across128 cases. Cached
pthread stacks persist between cases and are included in total-map counts.

The first native attempt used2,000 rounds and was interrupted by EV before
complete guest output; its serial log, command, executed source and host
interruption receipt remain under `threads/`. It has no timing result. The
bounded rerun changes only the workload iteration count and corresponding
reported work, not the kernel policy, verifier or limits. Ordinary case
intervals exclude thread creation and final teardown, include the start/end
barriers, and have no source-call observer. Full command durations are
retained separately in the overhead CSV.

This extends the existing [C proposal](budget-merge.patch) and retained
resource-aware body; it is not a fresh source-policy compilation. The
[earlier retained-state failure](lifecycle-analysis.md) still shows that code
rollback can leave fragmentation and ENOMEM. A native changed-policy oracle,
broader applications and general state recovery remain open. The memory
objects keep their matching older image; the267-function cohort uses its
own matching image. Both are partial native Linux with inherited subprogram
caps and unchanged instruction limits. No kernel/compiler/verifier change.
