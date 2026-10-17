# A list-wide robust offset could not describe two lock layouts

A layout migration can keep every robust-list pointer valid while making owner-exit cleanup select the wrong word. Linux's registered head supplies one link-to-word offset for the whole list, so mixed old/new node layouts cannot be described independently by that ABI. [Control](../../experiments/proto/archive/process-versions/robust-futex-mixed-layouts/README.md).

## What happened

On 2026-10-10 commit `67965a1f` records the mixed-layout diagnostic; [the history](../history/2026-10-10-proto-robust-futex-mixed-layouts-rounds.md) preserves its full report.

The [native KVM prototype](../../experiments/proto/archive/process-versions/robust-futex-mixed-layouts/README.md)
completed 30 cases, six per policy, with
[compressed raw output and checked analysis](../../results/px1-robust-futex-mixed-layouts-20261010a/).
Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63 ran four vCPUs; GCC 13.3.0
compiled the C++ diagnostic. Each child owned two locks in a registered list.
Proc confirmed the child blocked before changing its head offset. Two waiters
were confirmed asleep on the actual held words; a separate unmodified owner
and two waiters provided a uniform-layout reference.

Uniform offsets 8/8 and 16/16 cleaned up both words and woke both waiters in
every case. Mixed offsets 8/16 with head offset 8 cleaned up only the first;
changing the head to 16 cleaned up only the second. All 18 mixed cases left
one held word and one waiter asleep across at least 5 ms. Manual wakes drained
them without changing the word. In six mixed/offset-16 cases an unrelated
first-node field at offset 16 contained the held owner value: cleanup changed
that field to owner-death state while the actual first lock stayed held.
All references cleaned up both locks; 60 owners and 120 threads were drained.

## Root cause

The inspected [ABI head](../../kernel/include/uapi/linux/futex.h) carries one
`futex_offset`, not one per node. The inspected
[exit traversal](../../kernel/kernel/futex/core.c) reads that offset once and
adds it to each node address. `handle_futex_death` reads the resulting word
and compares its owner bits with the exiting task's TID. A nonmatching field
is skipped; a matching unrelated field can be changed. Source inspection
explains the observed words and wakes; individual cleanup calls were not
traced, and the existing image is not claimed to match every current checkout
file.

The mixed states violate the ABI's uniform link-to-word convention. This is
a migration trap, not a kernel bug or a supported pthread mutex layout change.
The previous [registration lesson](px1-robust-futex-exit-registration.md)
studied moving addresses while keeping this offset fixed; here even correct
list pointers and still-live storage could not make one offset describe both
layouts.

## Options and trade-offs

A migration can keep the relative link/word offset stable even when other
fields move. If that offset changes, all nodes in the registered list must
obey the new convention before owner-exit cleanup can run. A per-object tag
does not make the existing traversal understand different offsets; a stable
registration representation would need its own faithful ownership/lifetime
argument. These are constraints and options, not implemented product fixes.
Stable offsets restrict layout freedom; changing every node together requires
owner quiescence and more migration effort. Per-object tags are insufficient
for the existing Linux traversal. Neither native option establishes a stock
pointer contract or compiled switching performance; the design's shared-type
epochs must preserve the real registration ABI. [Design](../design.md),
[measured control](../../experiments/proto/archive/process-versions/robust-futex-mixed-layouts/README.md).

## Decision and rule location

[Design P4/P5, type epochs and Safety](../design.md) own faithful behavior,
layout agreement, retained abstract state and retirement. This adds evidence
for those obligations without changing the design or lesson index.
No BTF-generated migration, actual mutex recovery, pending operation,
concurrent owner mutation, PI lock, eBPF component or memory retirement was
tested. Raw futex wake success did not mean lock acquisition.

The offset store and clocks took 0.170–0.780 us; natural candidate returns
0.039–5.145 ms. Neither measures a complete migration pause. Boot TSC skew,
the selected `kvm-clock`, all scheduling outliers and raw output are retained.
All records parsed without serial repair; timings establish no bounds.

## Notice it early

Inventory head-wide offset conventions as well as per-object fields. Test two
layouts in the same registered list and place an owner-matching value in an
unrelated field at the alternative offset. That negative control exposed a
real write to the wrong field in `67965a1f`; inspect both words and both wakes.

## Related lessons

[Owner-exit registrations](px1-robust-futex-exit-registration.md), [pending roots](px1-robust-futex-pending-state.md), [traversal faults](px1-robust-futex-traversal-fault.md), [type safety units](function-type-safety-units.md).
