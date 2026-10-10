# A bounded owner-death walk made list order observable

## Evidence

The [native KVM prototype](../../experiments/proto/robust-futex-list-order/README.md)
completed 36 cases on Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63;
[compressed raw output and checked analysis](../../results/px1-robust-futex-list-order-20261010a/)
retain every case. A child registered 2,048 or 2,049 held robust nodes, then
blocked in a pipe read. Two waiters were confirmed asleep on the original
last two words. With the owner blocked, the parent swapped their list
positions using three pointer assignments. Every live word retained its
value, every member remained linked, and all addresses stayed writable.
Each case had a separate untouched reference in the same initial state.

At 2,048 nodes all words became owner-death state. At 2,049 nodes without a
pending entry, 2,048 words changed and the original last node remained held.
Swapping the boundary nodes retained that count but changed which lock was
omitted and which waiter woke, in all six cases. Restoring the original
links before owner exit restored the original outcome in six further cases.

When the original last node B was pending and outside the bounded prefix,
all 2,049 words changed. Swapping B into position 2,048 while leaving its
pending pointer unchanged left the other boundary node held: only 2,048
words changed. References retained all 2,049 cleanups in those pending cases.
All omitted waiters stayed asleep across at least 5 ms; manual wakes drained
24 candidates and 18 reference waiters without changing their held words.
The completed run reaped 72 owners and joined 144 threads.

## Cause and choices

The inspected [ABI header](../../kernel/include/uapi/linux/futex.h) defines
`ROBUST_LIST_LIMIT` as 2,048 to protect against circular lists. The inspected
[exit traversal](../../kernel/kernel/futex/core.c) counts visited entries,
including a pending node whose regular handling is skipped, then breaks at
that limit. Pending handling follows the loop. Thus the pending exception
can clean up one node outside the prefix, but moving it inside does not give
the walk an extra slot for another node. Unlike the
[faulting-node case](px1-robust-futex-traversal-fault.md), reaching the limit
breaks the loop rather than returning before pending cleanup.

These are measured word/wake outcomes and a source explanation; individual
cleanup calls were not traced, and the existing image is not claimed to
match every current checkout file. Lists are constructed ABI states, not
an actual pthread recovery implementation or a Linux bug.

Preserving the original order preserved native cleanup identities. Relinking
and restoring before any owner-exit progress preserved them here, but this
does not establish rollback after cleanup has begun. Treating the population
as an unordered set would lose this observable source behavior. Extending
the walk to clean up all nodes would also change the source's explicit limit;
it is not a semantics-preserving compiler continuation for this loop.

## Rule location and limits

[Design P4/P5, abstract state and Safety](../design.md) own faithful behavior
and migration/rollback obligations. Retained field values, list membership
and total cleanup counts were insufficient to characterize that state here.
This adds a lesson without changing the design or the LS-owned index.
No BTF generator, PI locking, eBPF admission, concurrent owner mutation,
code retirement, actual mutex recovery or memory reclamation was tested.

Relinking and clocks took 0.320–0.700 us; restoring links 0.160–0.190 us.
Those costs exclude quiescence and population checks. Natural candidate
returns took 0.421–1.297 ms. The guest selected `kvm-clock`; all outliers and
42 deliberate quiet observations remain in the evidence. All records parsed
without serial repair; these measurements establish no latency bounds.
