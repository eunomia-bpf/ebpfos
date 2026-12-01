# Retaining field values does not retain pointers into relocated objects

The recorded failure or scope limit shows why retaining field values does not retain pointers into relocated objects.

## What happened

On 2026-10-10 the prototype/archive workstream recorded the following evidence. These are its reported observations; this lessons workstream did not rerun the experiment.

Scalar migration left 100,000 aliases updating the old storage. BTF-offset
translation of explicitly registered aliases redirected every update to the
new objects; its planning cost was 1.77 ms versus 4.06 ms scalar copying.
Evidence: `results/px1-interior-pointers-20261010a/console.log.gz`.

Aliases to removed or widened fields required rejection; failed preflight
kept every published alias intact. BTF supplied offsets, not the closed
alias registry. `docs/design.md` Components/data/versions and Safety own
migration correctness; field-value equality alone does not establish its
abstract-state or pointer-preservation obligation.

## Root cause

Scalar field copying left aliases referring to the old allocation.

## Options and trade-offs

Keeping objects in place avoids pointer rebasing but constrains layout changes. Registered alias translation enables a supported relocation with planning cost and more metadata effort; it cannot infer all escaped pointers. Unknown/removed selectors must refuse. P4/P5 requires complete holders and abstract-state preservation, beyond native private-object tests.

## Decision and rule location

The existing rule remains in [CONTRIBUTING.md](../../CONTRIBUTING.md) (honest evidence and prototype scope) and [design.md](../../docs/design.md) (the relevant compilation, context, switching or performance property). The implementation detail above fixes or limits this diagnostic; it adds no admission policy.

Prototype work is listed in [implementation.md](../../docs/implementation.md); native/host controls do not establish compiled component execution.

## Notice it early

After migration, update through every registered alias and observe which allocation changed.

## Compiler-derived caller-local destinations, 2026-10-12

The [real parser relocation prototype](../experiments/proto/archive/loops/continuation-local-output-relocation/analysis.md)
keeps a child destination as a constant address relative to its current checked
caller record. All 750 correct comparisons match separate native Linux while
277 records move between live slots. A bounded negative destination stays in
the old slot: it also verifies, but 132 child stores overwrite the marked
retired local word and 54 caller loads/outputs become wrong. Source return
values and read streams still match. Moving only after the child returns
misses this live-destination failure; zero-valued/error calls can hide it in
the final output too. Full retired-slot checks expose those cases.

This uses compiler-derived addresses for two fixed local objects, not a closed
registry of all escaping aliases or reclaimed memory. The controller copies
400 bytes once between two slots of one map; both slots remain allocated.
All 554 correct/negative moves have observed address delta 512. Stock work
limits remain unchanged. Four raw attempts and adjacent CSVs preserve setup,
observer rejections and actual execution. Copying field values and redirecting
a still-live destination remain separate obligations under the existing design.

## Object instance identity without relocation, 2026-10-12

The [two-call parser experiment](../experiments/proto/archive/loops/continuation-interleaved-local-output/analysis.md)
uses fixed record addresses and still exposes wrong object identity. A shared
child destination causes 64 wrong outputs and 64 writes to the other caller's
local object. Six write an already-present value, so unchanged bytes cannot
establish the correct destination. The privileged diagnostic compares the
actual pointer with the selected call's expected object; all forms admit under
unchanged verifier limits. Correct forms preserve all 128 original comparisons.

Twenty-four wrong writes land while the other caller awaits its post-return
load, producing 24 additional first-call output failures. Sequential/reverse
schedules hide those failures. Two allocated records, source return equality
and memory bounds alone do not establish the call-to-object binding. All
25,000 entry checks and full source streams are retained in compressed raw;
this adds no pointer permission, alias registry or concurrency proof.

## Related lessons

[stale pointee layouts](stale-pointee-layouts.md), [source census authority](source-census-authority.md).

## Compiled migration of a contained graph, 2026-10-14

[RT's RCU list layout/CSV](../archive/experiments/rt-component-runtime/segcblist-layout-analysis.md)
moves one owned record from 416 to 424 bytes while preserving actual head,
next and pointer-to-pointer tail addresses. The C++ BTF generator enumerates
compatible by-value subobjects, checks all pointer values before stores, and
emits typed assignments to destination members. Every one of the 21 pointer
fields is either NULL or points at a supported contained subobject; non-NULL
callbacks and external references cannot be transferred by this policy.

Separate native/eBPF KVM guests match through 24 copies per guest, eight
external-node refusals, four reverse-default refusals, cancellation with old
source progress and eight partial-publication reversals. Destination
observations compare actual links against actual new members, so equal copied
scalar observations alone do not establish rebasing. The controller also
checks complete source/untouched record bytes in 56 places per guest. Both
allocations stay resident; complete external-alias discovery and physical
reclamation remain open. The earlier NULL-only migration policy remains
unchanged for other components. Raw `results/rt-segcblist-layout-20261014-{01,02}/`
and the linked analysis retain the first stale candidate-contract refusal and
final execution; this is a contained-graph conversion, not general reference
migration or a global ownership proof.

## Anonymous records and numeric union storage, October 14

[RT's fair-scheduler layout analysis/CSV](../archive/experiments/rt-component-runtime/fair-layout-analysis.md)
records a generator abort before KVM: a named field's nested struct type was
anonymous, so looking it up by global name failed. Walking actual BTF member
IDs retains that complete layout. The same source layout contains anonymous
lock-union alternatives. Unchanged complete pointer-free numeric storage is
now copied without choosing an active member; every alternative is checked
for pointer-free storage. Pointer unions, standalone bitfields, flexible
extents and root anonymous unions without retained enclosing members refuse.
Union interiors supply no pointer target selector.

The generated fair migration rebases eight pointer fields in 640/704-byte
owned records. KVM copies a real current-entity pointer in both directions,
refuses references into the other allocation before stores, and preserves old
progress through cancellation/rollback. Numeric lock storage is zero in these
guests; host controls separately copy nonzero union/bitfield representations.
No live lock-ownership transfer, escaped-alias discovery or scheduler routing
is established. The preceding RCU generated C remains byte-identical.

A second pre-guest refusal caught a different context mistake: using storage
schema BTF for the original read-only provider changed its physical ABI. The
logical signature still matched. Provider lowering keeps canonical callable
BTF, while owned entries and migration use their storage schema. Both physical
and logical contracts remain checked; no adapter coerces the mismatch. Four
passing KVM guests include an unchanged switch-only regression.

## Const fields and a larger contained graph, October 14

[RT's timer layout analysis/CSVs](../archive/experiments/rt-component-runtime/hrtimer-layout-analysis.md)
retains a refusal on an anonymous numeric union beside a pointer, followed by
illegal const-field assignments and BPF stack overflow before any guest.
Address a complete pointer-free union alternative only for its byte copy;
keep neighboring pointers independently typed, and exclude that anchor from
pointer-to-union targets. Const destination fields must already match before
stores; leave them untouched and omit enclosing clears. This supports retained
immutable values, not arbitrary construction of new ones.

The 85-pointer graph needs separate preflight and small typed copy subprograms
to reduce live values. A subsequent KVM refusal at 2,906 processed instructions
shows that a validation callee's NULL checks do not refine its caller's target
before a store. Retaining checks in the public migrator admits the complete
manager at 63,249, without changing verifier budgets. Both final guests match
24 copies, eight cancellations and eight partial-publication rollbacks over
152 requests. The first external-pointer control had supplied a valid NULL
for an empty queue; a timer/base link into the other allocation supplies a
real negative case. These finite private-graph results leave live aliases,
callback producers and physical storage retirement open. Prior fair/RCU
generated C remains byte-identical.


## Empty pointer unions and qualified addresses, October 14

[RT's inode/dentry layout analysis/CSVs](../archive/experiments/rt-component-runtime/dentry-layout-analysis.md)
reaches pointer unions, a const dentry name view and an empty PID array tail.
An explicit empty-value policy validates every addressable union alternative
before stores; it neither chooses an active member nor makes union interiors
pointer targets. Populated unions refuse. Any const alternative makes the
whole union read-only: destination values must already agree, and no enclosing
clear or alternate mutable-view write is emitted. A zero-element array exactly
at its fixed BTF end contributes no payload; this supplies no dynamic extent.

An actual KVM copy refusal found that exact qualifier spelling excluded the
inode's pointer to the owned operations table. A typed address may add outer
const, while nested qualifiers/tags and the prohibition on dropping const stay
checked. Eight actual pointers into another allocation and eight populated
unions refuse before writes in both final guests; 152 requests, 24 copies and
eight cancellation/rollback cycles preserve the supplied graph. This does not
supply all Linux aliases or an active-member policy for populated unions.

A stronger host case also catches losing an anonymous numeric aggregate when
an unnamed walk container is removed. Preserve its addressable leaves instead
of deleting its sole representation. The initial tool fails the checkpoint;
the final tool passes, with exactly the same dentry generated C/plan and the
same preceding fair/timer/placement generated C. Final host controls include
const-address rebasing and refusal of qualifier removal. The two final KVM
inputs remain identified separately from this later host-only repair.

## Empty records, bitfields and complete numeric union storage, October14

[RT's VMA layout analysis/CSVs](../archive/experiments/rt-component-runtime/vma-layout-analysis.md)
first refuses the memory descriptor's empty `mm_cid` record. Skipping a
zero-byte record must also keep member-overlap checking on the collected
members, rather than indexing that collection with the original BTF member
ordinal. Empty records contribute no values or pointer targets. Seven named
integer bitfields now use typed C field assignments with unchanged widths;
read-only fields must already agree. There is no bitfield address to rebase.

Each VMA also contains a16-byte anonymous numeric union exposed as two8-byte
members. Requiring a single full-size named alternative unnecessarily refused
this representation. A disjoint complete cover supplies its numeric byte
copies without choosing an active member or admitting pointers into the union.
Qualified pointer types are retained; unsupported non-NULL domains still refuse
before stores. New host controls preserve signed values, neighboring read-only
bits and nonzero numeric storage, and refuse external/empty-record/domain
addresses and non-default inverses. The preceding dentry generated C remains
byte-identical under the actual new tool.

A further pre-guest contract refusal recurs when declaration-only storage
roots disappear from emitted BTF. Defining each compiled version's actual
owned map retains the complete layout; runtime publication reuses that map.
No type-version check is weakened. Both final KVM guests match152 requests,
24 copies and eight cancellation/publication-rollback cycles with zero failures;
the complete compiled runtime admits at156,782 processed instructions. These
are private, quiesced roots with qualified pointers NULL, not a live Linux
alias, lock-transfer or callback-discovery proof. Earlier host and orchestration
failures remain distinguished from the four completed final/regression guests.

## Repeated pointer domains exceed stack and verifier work, October 14

[RT's load-average layout analysis/51 CSVs](../archive/experiments/rt-component-runtime/loadavg-layout-analysis.md)
reaches a larger runqueue graph: 251 pointer leaves, many with the same large
list-subobject target set. Repeating every target test in each copy helper
produces LLVM BPF stack and branch-range failures before KVM. Factoring typed
membership/translation emits, but returning many possible pointers preserves
too many caller states and rejects at 1000001 processed instructions. Making
stores independently checked scalar-returning functions then exposes the
same repeated work in preflight.

The C++ generator factors both checking and storing by complete BTF field
selectors into scalar-returning global functions. Every comparison/store stays
in generated C and is verified; all preflight still finishes before stores.
The complete plan and pointer target sets equal the first plan. No integer
address becomes a pointer and no target or verifier budget is removed. The
final compiled runtime admits at422228 processed instructions. Host tests
exercise non-NULL contained rebasing and final-pointer refusals; KVM's unused
runqueue pointers are NULL, with an external task-pointer refusal. Both final
guests retain24 copies, eight cancellations and eight registration rollbacks
over152 requests, while prior VMA/dentry generated C remains byte-identical.

Raw `results/rt-loadavg-layout-20261014-{01,02,03,04,05}/` separates the host
failure, two actual verifier-limit rejections, first passing pair and final
statistics-log pair. A report assertion incorrectly expected all global
success messages at level1: the kernel resets successful function logs there.
Remove that redundant receipt requirement and retain ordinary admission
statistics; detailed original-component logs remain. All three executable
objects and complete histories are unchanged by this observer correction.
Live Linux aliases, lock transfer and physical retirement remain open.

## Owned void/RCU references and bounded preflight, October 14

[RT's signal/wait layout analysis and CSVs](../archive/experiments/rt-component-runtime/signal-layout-analysis.md)
adds actual non-NULL references to the private task graph. A void child-wait
reference and RCU-qualified parent had no targets in the earlier generator.
The closed owned-reference policy now selects only actual retained subobject
addresses and rebuilds corresponding target addresses. The emitted fields keep
RCU tags; const, user/per-CPU, function and external-reference exclusions stay.
The first unconditional extension violated the previous NULL-only control;
an explicit migration policy preserves earlier default behavior and all three
preceding default generated migrations remain byte-identical. BTF alone does
not establish the required closed aliases, stable ownership or general RCU
lifetime handover.

The first compiled runtime rejects with a 704-byte combined stack, despite
passing source tests and the native KVM arm. Whole-graph preflight uses a
488/496-byte frame under its callers. Large graphs now reuse bounded sixteen-leaf
functions: every validation visit finishes before any copying visit. This
avoids both large live frames and a second full helper inventory. All 326
pointer leaves and 316 ordinary target domains remain; the complete plan equals
the rejected plan. A host control puts an invalid last pointer after hundreds
of scalar fields and checks that no destination byte changes.

Final complete runtime admission is 342980 processed instructions under the
unchanged limit. Separate KVM guests match 152 requests, 24 copies, eight
cancellations, eight publication rollbacks and zero failures. Typed PID, void
and RCU external references each refuse before stores in eight trials. Full
state reconstruction and 88 unchanged-record checks retain completed work
across cancellation and rollback. A fresh code-only KVM regression preserves
preceding objects and histories. These remain private owned roots under an
explicit inventory; Linux routing, full aliases/producers, lock transfer and
physical retirement remain open.


## Mutable numeric union views, October 14

[The VMA protection layout analysis and 53 CSVs](../archive/experiments/rt-component-runtime/protection-layout-analysis.md)
finds seven valid native cancellation copies refusing changed flags. Linux's
const `vm_flags` view overlaps a mutable `flags.__vma_flags` member. Treating
any const alternative as freezing the union requires obsolete inactive values
to equal current values. The C++ generator now uses a complete offset-zero
writable member of a pointer-free anonymous numeric union. A const enclosing
object, const-only alternatives and incomplete covers retain equality checks;
there is no qualifier cast or byte copy of pointers. The same rule handles
inode link counts. Host controls give128 copies/320 pre-store refusals, while
the old tool refuses64 valid inputs. All195 pointer target sets are retained.

Final separate native/eBPF KVM matches152 requests/456 direct source calls,
24 copies, eight cancellations, eight publication rollbacks and zero failures.
All34 comparisons include full state reconstruction and unchanged fresh
code-only histories/executable objects; the complete runtime admits at228674
processed instructions. Load-average/signal generated C stays byte-identical;
VMA/dentry output changes only where the mutable numeric views are selected,
without a new execution claim for those earlier migration objects. These
remain explicit private roots: live routing, all aliases/producers, lock
handover and physical reclamation are not established.

## Self-derived normalization can hide stale aliases, October14

[RT's file-reference layout analysis and55 CSVs](../archive/experiments/rt-component-runtime/fileref-layout-analysis.md)
moves a 192-byte owned reference record 64 bytes into its 256-byte replacement,
while keeping 576 file/credential bytes and their active union state in stable
storage. The existing BTF generator copies fourteen scalars and rebuilds four
typed aliases, without pointer-byte copies or a new phase interpretation.

An actual diagnostic counterexample then installs all four old aliases in the
copied inactive object. Deriving the report's base from that same stale anchor
normalizes its complete record equal to the correct copy in all eight trials.
An independently admitted C observer compares each alias against the actual
map-relative destination and reports all four wrong; restoring the typed copy
reports all four right. Both separate native/eBPF guests execute72 probes,
including 48 post-copy checks and 24 stale/restored checks. This is a report
false positive, not a generated-migration failure. Normalized scalar/selector
agreement alone cannot establish that an alias reached the new allocation.

The first passing pair and final explicit-counterexample pair keep all three
eBPF executable objects and twelve complete histories unchanged. Final guests
match152 requests/456 original calls/24 copies/eight cancellations/eight switches/
eight publication rollbacks/zero failures; a fresh code-only pair also retains
its preceding objects/histories. The complete runtime verifies at 8679 processed
instructions and the independent observer at 131 under the unchanged limit.
These remain private roots: preserving unchanged credential storage avoids
unnecessary union conversion, but supplies no Linux alias discovery, live
routing, general lifetime transfer or physical-reclamation proof.
