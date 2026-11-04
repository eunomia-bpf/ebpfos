# Affine loop indices in diagnostic layouts, 2026-10-03

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The generic entry-root rule now bounds a positive, signed-nonwrapping affine
loop index using LLVM ScalarEvolution's initial and exact final values.
Their range is intersected with the existing context-free SCEV range. The
GEP must be inside the recurrence's loop, which must have a single exiting
block. This retains correlations lost by the ordinary range without changing
the source GEP, loop, branch or memory operation. Unknown or empty ranges,
out-of-bounds indices and access sets above the existing eight-slot allowance
keep the established fallback. Map extents, keys, stack allowances and stock
verifier limits are unchanged; no kernel change is made.

The targeted blocker class was scalar-pointer dereference failures: 28
functions in the previous paired census. A finite-integer-expression trial
changed none of their layouts and was discarded. The endpoint rule changes
only `rcu_segcblist_accelerate` among all 269 freshly attempted roots in this
full pair. Its loop starts at 2 or 3 and ends at 3, while the ordinary SCEV
range also included 4, outside the four-element array. The new finite layout
has a 120-byte parent, four pointer fields, eight objects and a 144-byte
caller-stack estimate. Complete unknown map contents initialize the mirrors;
child pointers come from checked lookups. In the control a loaded pointer is
scalar and its dereference fails. The candidate passes the stock verifier
with 243 processed instructions and 16 total states.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, `results/s-busybox-loop-indices-20261003/full/`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#loop-endpoint-indices).
