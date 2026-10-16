# Include useful data work, fork checks and allocation teardown

The revised memory policy reduces per-case total cost52.9–72.0% across the
twelve ordinary case/pair comparisons. The largest data case with snapshots
retains52.9/54.6% reductions, including setup and teardown. Complete protected-
record process cost is0.436–0.438x native, versus1.110–1.290x for original
compiled decisions. All record data/checksums agree across versions.

Other whole-command compiled/native ratios span BusyBox1.002–1.051x,
syscalls/pipe1.037–1.058x, RR workers1.147–1.406x and accounting1.405–1.839x.
These mixed costs remain visible alongside the targeted benefit. Copy/guest
differences in those jobs are not attributed to the memory-policy change.

Raw: `results/ev-eval-20261016-14/ordinary/`. Each of two ordinary KVM pairs
runs BusyBox, RR workers, syscalls/pipe, accounting and the new protected-record
workload. The compiled guest alternates original/revised memory decisions
while all272 entries stay installed. Native runs separately on the same
execution image; all271 other object inputs are identical across versions.
The second pair reverses guest order. Report per-case medians with native8,
original4 and revised4 samples per pair.

[All commands](records-workloads.csv), [command ratios](records-ratios.csv),
[record lifetime medians](../usefulness/records-benefit.csv),
[each record case](../usefulness/records-samples.csv).
Total per transaction includes allocation, snapshots, validation and teardown.
It is an application-work estimate, not predicate-call latency. The measured
loop maintains an expected array as well as real protected records; its
validation work is deliberately retained in the reported cost. Child snapshot
work is serialized, not concurrent-writer throughput. Source observation stays
in separate counted guests and no observer cost is subtracted.

Unrelated benchmark differences across loaded copies or guests are not
assigned to the policy. Earlier input-grouped per-call memory spans retain
their original one-entry scope and observation limits; no per-call cost for
all272 functions is inferred. This remains a small synthetic protected-table
workload, not evidence of production application benefit or a compiler speedup.
