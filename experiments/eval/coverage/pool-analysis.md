# Count real memory-predicate calls as allocation pools grow

This run selects one already-linked ordinary memory entry,
`is_mergeable_anon_vma`, with the previously verified complete-source original
and agent-revised bodies. It adds no admission or whole-subsystem coverage.
The function belongs to the fixed canonical BusyBox trace, but these selected
timed pool loops establish only this entry's use. Other kernel code stays native.

| Explicit-unlock pool | Native calls, two fixed loops | Original calls | Revised calls | Original/revised return | Post-call map_count |
|---:|---:|---:|---:|---|---|
| 1 | 65,536 | 32,768 | 32,768 | true / false | <128 |
| 8 | 8,192 | 4,096 | 4,096 | true / false | <128 |
| 32 | 2,048 | 1,024 | 1,024 | true / true | ≥128 |
| 64 | 1,024 | 512 | 512 | true / true | ≥128 |

All four default-locked cases have zero timed calls in native and both compiled
bodies. Each fixed loop performs 16,384 updates, so observed unlocked counts
are two predicate calls per pool rotation, not two calls per update for every
allocation. The counter does not identify which buffer caused each call.
Small revised pools retain two extra warm/timed VMAs; larger pools have the same
VMA counts as the original. Source guards and the measured return/regime pairs
support the conditional-benefit interpretation; API names alone do not establish
entry coverage. [Per-case counts](pool-policies.csv),
[all return observations](pool-decisions.csv), [resources](../usefulness/pool-resources.csv).

Separate counted guests use removable fentry/fexit programs, naming only the
parent during timed loops `ev-pool-0` through `ev-pool-7`. Allocation, fork/COW,
fault children, logging, BusyBox and controller work are excluded. Fexit reads
the real 8-bit Boolean and mm's map_count after the call. This is a post-call
snapshot, not proof of every source input or field's concurrent lifetime.
Entry and return totals both equal 115,200 per counted guest, 230,400 combined,
with zero decode errors or recursion misses. The totals include concurrent
switching windows; fixed calls alone are the table above. No per-call timings
are collected here, and the counted runs do not estimate ordinary cost.
[Counter totals](pool-counter-totals.csv), [phases](pool-hits.csv),
[attachments](pool-attachments.csv), [misses](pool-misses.csv).

The other four fixed job names have zero target calls under this deliberately
restricted observer; this does not say those workloads never reach the entry.
Native restoration is checked by entry bytes and fresh application work; the
compiled-only counter does not follow restored native execution in those guests.
[Timed job counts](pool-job-calls.csv).

Raw: `results/ev-eval-20261016-27/`, six successful real KVM guests; only the
counted pair supplies these calls. [Setup](../overhead/pool-analysis.md),
[benefit and negative cases](../usefulness/pool-analysis.md).
