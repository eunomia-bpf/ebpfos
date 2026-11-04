# A copied XArray cursor did not carry the loop's advance flag

An XArray marked search has a live source local beyond its public cursor.
Treating every bounded-step entry as a fresh advance skips candidates.

## What happened

The [2026-10-11 native marked-walk prototype](../../experiments/proto/archive/native-abi/xarray-marked-steps/analysis.md),
raw `results/proto-xarray-marked-steps-20261011/`, measures 1,440 cases in a
real KVM guest. Six private array shapes and restarted/positioned cursors
are searched under one uninterrupted RCU scope. A source-style walk and
separate bounded function agree on every traversal-event array, result and
full final cursor. The exported Linux function independently agrees on all
results/cursors. There are 1,647 pending returns and zero unexpected failures.

Resetting `advance` at step entry changes 320 results/cursors even while
retaining `struct xa_state`. Twenty-four cases rewind a multi-index sibling
to its range head, 603 retain the same index across ascent/descent, and 96
need more loop visits than tree levels. Counts include three quantum variants
of each query. The longest search uses nineteen visits in a seven-level tree.
This is native reader-state evidence, not BPF admission or a universal bound.

## Root cause

`advance` distinguishes advancing beyond an already processed slot from
searching the candidate at the current slot. Root entry, ascent and marked-slot
movement can make it false; descent must retain that value. The public cursor
stores index/node/offset, but not this local. Ordinary index/depth monotonicity
also fails: multi-index normalization moves to a lower range-head index,
and tree traversal can ascend and descend without changing the index.

## Options and trade-offs

Resetting the flag uses less live state but changes
the tested search. Retaining cursor, flag, initialization/completion phase,
maximum and mark preserves the observed native behavior at 73 conservative
logical bytes before padding, excluding output/diagnostics. That is no BPF
transport measurement. Inferring an actual structural ranking relation adds
compiler work; bounding visits by tree height truncates the tested walk.
No performance benefit or general ranking proof is measured here.

## Decision and rule location

[Design Execution/P3/P4/P7](../../docs/design.md) owns faithful bounded steps, unchanged
verification limits and preserved reader context. The compiler and U own the
actual node-pointer and re-entry contracts. This finding supplies source
constraints and no new verifier exception, source guard or admission credit.

## Notice it early

Inspect locals live across the actual backedge in addition to public iterator
fields. Exercise resumed positions, root searches, ascent/descent, range
siblings and free-slot searches. Compare final cursor state as well as return
value: a completed free-slot search can return NULL with a valid node cursor,
so NULL alone is not a pending/absence/completion protocol.

## Related lessons

[Source completion versus loop caps](loop-caps-short-io.md),
[live continuation resources](continuation-live-resource-transport.md),
[actual-core cuts](px2-cold-outlining-proof-work.md),
[pre-loop scalar snapshots](checkpoint-scalar-snapshots.md).


## Interval-tree parent-walk phases, 2026-10-11

The [native interval-tree prototype](../../experiments/proto/archive/native-abi/interval-tree-search-steps/analysis.md)
recurs on the same problem: the current node is insufficient without the
source control position. Linux's augmented-tree macro and an independent
linear overlap scan agree with the relocated 32-byte stepped state in all
3,456 KVM comparisons. There are 35,647 pending returns, with budgets of
one, two, four and eight phase actions. The private trees remain unchanged
and allocated throughout; this is no BPF admission or concurrent-reader
claim. Raw: `results/proto-interval-tree-search-steps-20261011/`.

Replacing an upward-walk phase with a right-subtree phase on pending entry
changes 934 sequences: 485 mismatch and 449 reach a diagnostic watchdog.
Keeping the node and query endpoints does not repair the lost position.
The chosen cut performs parent lookup and the previous-child comparison
before yielding; a cut between them would also have to carry that child
pointer. State shape follows actual cut edges, rather than public iterator
fields or a fixed universal frame. Full-traversal work and one first/next
call's work remain distinct: maxima here are 453 and 32 phase actions.

On a source downward edge the augmented-maximum invariant implies a suitable
right child even without a NULL check. The native construction and linear
oracle support that tested relationship; BTF field types alone do not prove
it. Preserve source construction and reader context and carry the exact
control position and live values. Typed transport, generic LLVM lowering
and unchanged-limit verifier admission remain obligations for the compiler
and U. This extends the existing continuation-state lesson, adding no
annotation, source guard, loop cap or verifier exception.


## Nested sentinel scans need both reset boundaries, 2026-10-11

The [strcspn prototype](../../experiments/proto/archive/native-abi/strcspn-nested-steps/analysis.md)
recurs on the same control-position problem. In two completed stock KVM
guests, the selected real Linux function rejects as global and static with
`infinite loop detected at insn 29`, while private map-backed steps of one,
four and sixteen actions admit under unchanged limits. Native compilation
of the saved Linux IR, an independent byte-set oracle and relocated native
step state agree in all 6,348 comparisons on immutable strings, across
318,835 pending returns. Raw: `results/proto-strcspn-nested-steps-20261011/`;
the analysis has adjacent cases, inputs, admission and summary CSVs.

Resetting the reject cursor on every pending INNER return produces 1,864
observed scalar-state cycles. Carrying that cursor into the next input
character changes 1,341 completed answers. Preserve the inner cursor
within one reject scan, but reset it at the source's next outer iteration.
The sampled input byte and OUTER/INNER/DONE position belong in the tested
16-byte scalar cursor alongside both offsets. Source reset edges, rather
than a general rule to retain or clear every cursor, define continuation
state. The largest tested call takes 17,220 actions; a quantum is pending
work, never a completed prefix.

This does not establish mutable-string observation equivalence: the native
step reloads the first reject byte between input bytes, whereas the saved
optimized IR caches it. Inputs remain live and unchanged. BPF entries are
loaded only; their private 512-byte buffer checks supply no kernel string
extent, typed pointer lifetime or generic LLVM transformation. Verifier work
rises from 58 to 23,762 processed instructions at one versus sixteen actions
although the latter fixture is still only 60 translated slots. No timing,
maximum safe quantum, WK gain or new verifier exception is claimed.


## Radix lookup restarts reset output state, 2026-10-11

The [radix retry prototype](../../experiments/proto/archive/native-abi/radix-retry-ranking/analysis.md)
recurs on source control position. Native compilation of the saved Linux
lookup IR, instrumented at its three volatile pointer-read sites, matches
complete pointer-read arrays and final answers/output pointers against a
relocated stepped reader in all 4,500 KVM comparisons. An uninstrumented
native copy agrees on all 1,500 resulting stable layouts. Raw:
`results/proto-radix-retry-ranking-20261011/`, with adjacent analysis and CSVs.

There are 151,260 pending returns. Eleven-level descent with 257 selected
retries takes 2,838 descents: height bounds one unchanged pass, not restart
work. A deliberately height-capped diagnostic stops 600 rows early; it is
not a source NULL result. Omitting parent/slot reset at root restart changes
360 completed outputs even when the returned payload or NULL still agrees.
A direct-root completion must publish NULL parent and root-head slot,
whereas an out-of-range return leaves the caller's outputs untouched. Pending
state, NULL answer and output publication therefore need distinct meanings.

The cursor is 56 bytes; output destinations and lifetimes remain separate.
Synthetic synchronous publishers preserve root-before-old-slot-marker
ordering on private manually built paths, not actual Linux insertion,
shrinking, concurrent RCU lifetime or all memory observations. The stepped
BPF continuation is not compiled or executed. Four stock loads separately
show unchanged and partially unrolled globals failing restart; static
controls fail earlier on pointer-contract loss, recorded in the
[verification-boundary lesson](px2-global-loop-caller-bounds.md).
Source retries and exact reset/publication edges remain obligations for
Design Execution/P3/P4/P7, with no source cap or verifier exception.

## The saved LLVM walk also needs its live state, 2026-10-11

The [actual compiled XArray cuts](../../experiments/proto/archive/loops/xarray-compiled-steps/analysis.md),
raw `results/proto-xarray-compiled-steps-20261011/`, transform the retained
prepared `xas_find_marked` rather than the earlier handwritten walk. A C++
LLVM pass spills cross-block SSA/PHIs, cuts the one latch edge, and dispatches
re-entry to the actual header. The continuation has 56 u64 cells (448 bytes)
beside a separate 56-byte cursor. It carries phase and original live values,
including `advance`, instead of inferring progress from the public cursor.

In the final native KVM matrix, all 4,320 result/full-cursor/source-event
comparisons match across eight private ordinary XArray layouts and call groups
1/4/16. There are 383 pending returns and at most five calls. Resetting phase
to initial on pending changes 115 completed cases despite retaining the cursor;
33 cases per group complete with NULL and an actual node cursor. Relocating
the record at every pending return preserves the observations. The earlier
native Linux prototype remains the evidence for multi-index rewinds and deeper
trees; those cases are not repeated in this saved-unit fixture.

The original rejects under stock KVM for an infinite loop after 130 processed
instructions. Correctly deriving cursor field addresses from the checked
cursor permits step/group admission at 729/748/808 instructions. Naive integer
spills of those addresses reject at a cursor store; that recurrence is retained
in [the scalar-pointer lesson](loaded-pointer-is-scalar.md). A 487-slot admitted
step is larger than the 328-slot original, so smaller code and verifier progress
are separate observations. Private unchanged trees and bounded cursor storage
leave typed-node lifetime/authority, concurrent source behavior and arbitrary
execution-context re-entry unproved. No BPF entry executes or WK gain is counted.

## The ordinary load also writes its public cursor, 2026-10-12

The [actual `xas_load` cut](../../experiments/proto/archive/loops/xas-load-verified-steps/analysis.md)
inlines its real start helper and cuts the emitted ordinary descent loop.
It has no marked-search `advance` local; its entry PHI and other live values
remain in 192 bytes of adapter/spill storage beside the 56-byte cursor.
All 2,556 separate-native/JIT comparisons preserve the full cursor, result,
38,566 source events and unchanged input tables. Primitive/group verify
independently, and one-call entries make 1,780 pending returns. Unlike the
earlier marked-walk load controls, these admitted entries actually execute.

NULL, a tagged node above the requested shift, an encoded value and an internal
retry/zero entry are distinct source results. Cursor stores occur during the
walk and remain in the exact native access schedule; a cursor cannot stand in
for source control position and its loaded entry. The selected source build
omits multi-index handling, unlike the guest kernel build; the standalone
native oracle compiles the same extracted source IR. Private fixed layouts,
diagnostic nofault tree reads and mapped cursor storage supply neither RCU
lifetime, concurrent publication nor compiled dispatcher admission. Raw
`results/proto-xas-load-verified-steps-20261012-02/` and adjacent CSVs retain
that scope and the initial host declaration failure.
