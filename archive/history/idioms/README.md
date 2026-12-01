> Current compiler and verifier decisions are in [compilation](../../../docs/design/compilation.md),
> [verifier scope](../../../docs/design/verifier-scope.md) and [shared data](../../../docs/design/shared-data.md).
> The dated idiom records below retain measured mechanisms and limitations;
> earlier dispatch, inserted-guard or verifier-budget policies are historical,
> superseded by [the decision log](../../../docs/design/changes.md).

# Kernel idioms: end-state designs and closure tests

These notes implement the [end-state design](../../../docs/design.md), especially
P1–P4, typed shared data and versions, and closure testing. BTF proves
layout, not allocation, lifetime, ownership, RCU protection, CPU instance
or permission to write. Broad rollout remains stopped.

Current work follows the [whole-image compiler-rule table](../../../experiments/v-verifier/WHOLE-IMAGE.md).
Read-only pointer chains now use independently checked BPF word readers;
the original SRCU counter reader matches native in 4,096 separate KVM pairs.
Address-use analysis also handles volatile links without LLVM read-only
attributes; a generic link/barrier control matches in another 4,096 pairs.
Equality-only incomplete-record and callback inputs use stock zero-extent
untrusted pointers, preserving their actual addresses and logical source types.
Comparisons grant no dereference authority; explicit contracts, encodings,
ordering, calls and escapes are excluded. A generic address-identity control
matches in 4,096 separate native/eBPF KVM pairs.
The same closed read graphs now cover pointers loaded from source global
cells, retaining their loads and ordering; a global-table/chain control also
matches native in 4,096 KVM pairs.
Whole-image preparation retains complete read graphs and source prototypes on
extracted callee declarations, including non-first pointer inputs. Available
bodies are rechecked; preparation removes stale profiles after a body changes.
The profile supplies neither memory authority nor a replacement callee.
Loaded read cursors may also be saved in complete, mutable, unowned source
slots. A separate SSA-origin check excludes incoming pointers, unavailable
externs and narrow address steps; the complete use graph still excludes pointee
writes, atomic reads and escapes. Results from compiled callees retain their
logical source prototype and supply only scalar address bits; each downstream
read uses the ordinary reader. Forwarded writable records require the exact
source subobject, including qualifiers and annotations, and the complete callee
extent. Extraction preserves these prototypes; an extent alone cannot reinterpret
pointer slots.
Closed scalar-only read graphs also use ordinary checked readers for fixed
record fields, unions, bitfields and indexed arrays. Their input needs no native
record capability; source linking types, NULL branches, offsets, widths and
volatile observations remain intact. Stores and escapes retain their contracts.
The whole-image admission delta is pending WK's next full run.

M2's [source census](../../../experiments/m2-busybox-set/IDIOMS.md) ranks direct
type prevalence on the 1,012-function `2d3e88d9f` cohort:

| Investigation order | Roots | Design |
| --- | ---: | --- |
| Per-CPU | 460 | [CPU instance and context](per-cpu-pointers.md) |
| Lists/trees; container candidates | 260; 122 | [Links and enclosing objects](lists-container-of.md) |
| Tagged-pointer candidates | 99 | [Encodings and discriminants](tagged-pointers.md) |
| RCU; protected-load candidates | 97; 51 | [Scopes and reference escape](rcu-protected-pointers.md) |
| User-copy APIs | 34 | [Bytes and fault results](user-copies.md) |
| Unions/bitfields | Not separately measured | [Alternatives and storage units](unions-bitfields.md) |

The sets overlap. These are source measurements, not closure admission
counts or predicted gains. A closure passes only when all its idioms have
valid lowerings.

## Effect designs and current pilots

Workstream U owns [locking](locking.md), [allocation/ownership](allocation.md),
[reference counts](reference-counts.md) and [field writes](kernel-writes.md).
The optional scope candidates have conditional safety arguments for
[protocol loops](protocol-loops.md) and
[type-level write authority](kernel-writes.md#type-level-write-authority);
whole-image acceptance remains pending.
The late [source-unreachable exit rule](unreachable-exits.md) preserves real
registered terminals while materializing otherwise missing BPF exits.
M2 owns the component-switching safety design. Designs describe supported
subsets separately from open stock-verifier representations.

| Idiom | Design written | Completed closure pilot functions | Admitted | Running |
| --- | --- | --- | ---: | ---: |
| Scalar/array/buffer writes to private bounded storage | Yes | [U's scoped body list](../../archive/experiments/u-imports/STATUS.md), including two inlined queue diagnostics | 68 | 68 |
| Private reference-counter protocol (no lifetime transfer) | Yes, scoped numeric subset | `__file_ref_put`, `__file_ref_put_badval`, `refcount_dec_if_one`, `refcount_warn_saturate`, `refcount_inc.3570` | 5 | 5 |
| Locks/IRQ-saving/mutexes | Draft, producer/context mapping unresolved | None | 0 | 0 |
| Allocation/free and ownership transfer | Draft, owned producer/slots unresolved | None | 0 | 0 |
| Reference counts | Draft, compiled ownership contract unresolved | None | 0 | 0 |

Write pilots compare 2,048 distinct cases in separate four-vCPU KVM guests; they do
not establish general shared-object authority, type migration or switching.
[Evidence](../../archive/experiments/u-imports/WRITE-CLOSURES.md).
[Full buffer closure](../../archive/experiments/u-imports/BUFFER-CLOSURES.md).
The [counter closure](../../archive/experiments/u-imports/COUNTER-CLOSURES.md) adds
1,024 identical cases for the original CAS/saturation/dead-zone bodies.
Ownership-producing gets/puts, destruction and concurrency remain unproven;
numeric atomic success does not create a verifier reference.
The [increment/decrement closure](../../archive/experiments/u-imports/REFCOUNT-INC-CLOSURES.md)
adds one distinct body, with both operation orders in one admitted caller,
1,024 identical pairs and fresh canonical admission. Neither these counters
nor the expanding private-write subset proves general ownership or locking.
The [FIFO constructor/consumer closure](../../archive/experiments/u-imports/KFIFO-SOURCE-CLOSURES.md)
adds four original bodies over private borrowed backing storage. Three source
consumers keep their loops and barriers; the complete constructor is ordinarily
inlined into its allocating caller frame. Its 1,024 paired cases include
wrapped refill/read and peek without advancing. Allocation/free, shared
publication, concurrency and the earlier smaller backing context remain open.
The [record FIFO closure](../../archive/experiments/u-imports/KFIFO-RECORD-CLOSURES.md)
adds six distinct source bodies with the repeated constructor. The producer
constructs one- and two-byte headers; original consumers peek, truncate reads
and skip whole records. All seven closure bodies pass stock admission and
match 1,024 separate four-vCPU KVM pairs. This remains a private borrowed-buffer
protocol; it adds no allocation, lock or lifetime-reference coverage.
The [linear FIFO output pilot](../../archive/experiments/u-imports/KFIFO-LINEAR-CLOSURES.md)
links two more original exports into that same source-created record protocol.
Both optional tail-pointer paths, masked physical offsets and unmasked record
cursors pass stock admission and match 1,024 separate KVM pairs. Empty record
tails remain untouched. This adds two private write bodies and no general
contiguous-view, ownership or synchronization contract.

## Common pointer contract

Arguments come from verified component exports or typed hardware entries.
The calling closure supplies a pointer whose allocation, extent, type
version and lifetime are already established. Members may verify in caller
context with direct BPF calls. Across components, linking checks BTF
signatures and layout versions; callee annotations cannot manufacture
missing caller facts.

LLVM, ELF and emitted BTF must agree on callable visibility. Actual private
closure members can retain their complete callers' pointer bounds; public
exports require independent typed extent/lifetime contracts. A flexible
header's BTF size is not its backing allocation extent. The existing C++
debug/ABI pass preserves that distinction after internalization; see the
[event-reader control](../../../experiments/v-verifier/TYPE-CLOSURE-EVENTS.md).

Preserve nullable, read-only, owned, per-CPU, RCU and user-memory kinds.
An integer address is not a trusted object. Mutable buffers need proven
extents and ownership, not guessed record types. A borrow cannot outlive
its object or consume someone else's reference. Writes obey field ownership
and source synchronization. Type migration covers all components touching
the changed layout, as specified by the design.

The runtime and services are themselves compiled eBPF plus single-opcode
KOperations. Existing stock helper/kfunc names below describe verifier
contracts; they do not authorize leaving Linux machine-code dependencies
in a completed closure. A Linux KVM test bed does not establish an all-eBPF
boot.

## Evidence required

Select two or three real cohort functions with small complete callee
closures. Extract original IR without cutting or replacing callees. Compile
the closure, admit the eBPF driver and members with the stock verifier, and
exercise them in four-vCPU KVM. Build inputs through owner exports where
available; otherwise use explicit valid fixtures of actual source layouts.
Run the same source closure natively in a separate oracle process or guest
on the same logical inputs. Compare values, bytes, errors and state;
pointer results compare fixture object identity, not unrelated addresses.

Report selected functions, closure members, admitted, running, cases,
differences and raw failures. Empty objects, uncalled members, truncated
loops and unresolved callees prove nothing. Historical substitution
experiments are not closure proofs. Current evidence and unproven subsets:
[workstream V status](../../../experiments/v-verifier/STATUS.md).

## Current closure evidence

All six type designs are written in end-state form. The
[list-predicate closure test](../../../experiments/v-verifier/TYPE-CLOSURE-LISTS.md)
executes `is_mergeable_anon_vma` and `reusable_anon_vma`: **2 admitted / 2
running, 768 paired cases, zero differences**. It covers list predicates;
general linked-list traversal remains unproven. The
[container callback test](../../../experiments/v-verifier/TYPE-CLOSURE-CONTAINERS.md)
executes two real augmentation callbacks: **2 admitted / 2 running,
2,048 cases and post-states, zero differences**. It proves enclosing views
when complete compiled callers retain the original region capability;
general BTF-only casts and shared-object lifetime remain open. The
[integer-union closure test](../../../experiments/v-verifier/TYPE-CLOSURE-UNIONS.md)
executes `can_vma_merge_left/right`, including their shared source callee:
**2 admitted / 2 running, 2,048 paired cases, zero differences**. The
[bitfield closure test](../../../experiments/v-verifier/TYPE-CLOSURE-BITFIELDS.md)
adds `tracefs_d_revalidate`: **1 admitted / 1 running, 1,024 paired cases,
zero differences**, for an unsigned read from bounded private storage.
The [event-reader closure test](../../../experiments/v-verifier/TYPE-CLOSURE-EVENTS.md)
adds `rb_event_length` and `ring_buffer_event_length`: **2 admitted / 2
running, 16,384 paired cases, zero differences**. These two configured-image
functions are outside the BusyBox trace and add zero traced coverage.
There are now three unsigned bitfield-read pilots. The
[private update pilots](../../../experiments/v-verifier/TYPE-CLOSURE-BITFIELD-UPDATES.md)
add `alps_decode_buttons_v3` and the diagnostic inlined `kset_init` constructor:
**5,376 paired cases, zero differences**. ALPS retains its named body and
adds one confirmed function; its 256 overlapping packet/output cases retain
all source rereads between updates. Kset's source export creates its own
lists in the allocating frame, with live byte/pointer observations; the
unchanged join excludes its inlined root. Shared/atomic updates, general pointer unions and other extraction forms
remain open. The [source-created pointer-alternative pilot](../../../experiments/v-verifier/TYPE-CLOSURE-DYNPTR.md)
adds four complete named descriptor exports: **4 admitted/running, 2,048
paired cases, zero differences**. The original constructor establishes the
LOCAL alternative and actual backing pointer; source adjustment and data
queries preserve transitions and returned identities. The admitted fixture
reads the unchanged backing pointer and all backing bytes. Dereferencing the
adjusted returned view remains rejected at an unbounded upper-half scalar
reload, with that control retained. Other alternatives and public lifetime
contracts are unproven; two exports were already counted by U.
The [tagged mapping reader closure test](../../../experiments/v-verifier/TYPE-CLOSURE-TAGS.md)
adds `folio_anon_vma` and `folio_mapping`: **2 admitted / 2 running,
64 paired cases, zero differences**. A C++ pass carries proven scalar tags
through private read-only calls while preserving actual encoded fields and
pointer capabilities. Unknown aliases, shared publication and general
decoding authority remain open. These configured-image leaves add zero
BusyBox-traced coverage. RCU and user-copy designs still have no completed
end-state closure pilots; explicit-index per-CPU pilots are recorded below,
with current-CPU protection still open. The [bounded record lookup/copy closure](../../../experiments/v-verifier/TYPE-CLOSURE-RECORDS.md)
adds `rb_iter_head_event` with the already proved `rb_event_length` callee:
**one new admitted / running function, 1,024 paired returns and forty-word
post-states, zero differences**. This uses a real 96-byte private source tail
and 64-byte persistent output; the 64-byte source control rejects. The
validator `rb_validate_buffer` remains rejected at cursor alignment. This
proves neither general record validation nor Linux linked-list traversal.
Across V's type pilots there are **23 distinct confirmed configured-image source functions,
eight BusyBox-traced functions and 40,000 paired cases**. M2 joined the tagged pair
after replaying the archived C++ extractor against pinned IR and raw BTF; the
new record closure uses pinned raw BTF directly and its source/body/execution
join succeeds. The changed ELF is not re-pinned. These scoped closures do not
establish an eBPF boot.

The [open producer-contract audit](../../../experiments/v-verifier/TYPE-CONTRACT-AUDIT.md)
refines per-CPU slot/pointee, RCU scope and user-copy fault semantics against
pinned source/BTF. Corrected original-module dependency measurements identify
two small per-CPU candidates; GS lowering and hidden assembly callees remain
obligations. This host audit adds zero admitted/running functions and does
not remeasure verifier classes.

The [postorder-tree contract experiment](../../../experiments/v-verifier/TYPE-CLOSURE-TREES.md)
adds two complete compiled closures but zero admitted/running functions.
Integer-stored aligned encoding is preserved by an opt-in C++ rule; stack
pointer returns and parent-word decoding remain separate restrictions. A
caller-slot return ABI rejected in stock KVM was removed. These negative
pilots added no accepted functions and did not prove traversal.

The [flag-union/callable-identity closure](../../../experiments/v-verifier/TYPE-CLOSURE-VMA-NOTIFY.md)
adds `vma_wants_writenotify`, `vma_needs_dirty_tracking` and the shared original
`vma_fs_can_writeback`: **three source functions admitted/running, 4,096
paired returns and forty-word states, zero differences**. Exact-object
canonical admission retains all six bodies, and the source/body/execution
join succeeds. This proves whole private VMA/ops inputs, source flag-union
views and actual compiled callback-presence tests. Files have NULL mappings;
inode writeback, indirect fault invocation, concurrency and public contracts
remain open. At that step V had **15 distinct configured-image source functions,
eight BusyBox-traced functions and 27,456 paired cases**. Per-CPU, RCU and
user copies still have no completed closure pilots; the tree failures persist.

The [head-page mapping closure](../../../experiments/v-verifier/TYPE-CLOSURE-PAGE-ADDRESS.md)
adds the complete `page_address_in_vma` source body: **one new admitted/running
function, 2,048 paired returns and forty-word states, zero differences**,
including 36 successful address results. Actual private callers establish
the head-page equality and a complete bounded tagged producer; the compiler
retains its real decoded base under the source tag condition. Exact-object
canonical admission and source/BTF/body/execution joining succeed. Files are
absent; tail pages, independent public decoding, RCU/refcount protocols and
concurrent MM lifetime remain open. At that step V totaled **16 configured-image source
functions, eight BusyBox-traced functions and 29,504 paired cases**. This adds
zero traced coverage and does not resolve the earlier tree failures.


The [explicit CPU-instance closure](../../../experiments/v-verifier/TYPE-CLOSURE-PERCPU-CAPACITY.md)
adds `arch_scale_cpu_capacity`: **one new admitted/running source function,
2,048 paired returns and forty-word states, zero differences**. The final
fixture owns eight whole source-BTF objects and observes both fields and all
offsets. C++ proves all pointer/table stores and valid actual indices; the
source's volatile loads, branch and original prototype remain. Exact-object
canonical admission and the source/BTF/body/execution join succeed. This is
one scoped read-only explicit-index pilot, not a current-CPU/context,
`MEM_PERCPU`, source-setter or concurrency proof. Superseded scalar-view
fixtures are excluded. At that step V totaled **17 configured-image admitted/running source
functions, eight BusyBox-traced functions and 31,552 paired cases**. RCU and
user copies remain zero; more complete per-CPU pilots remain unfinished.

The [CPU-instance update/query closure](../../../experiments/v-verifier/TYPE-CLOSURE-PERCPU-UPDATE.md)
adds the original `arch_set_cpu_capacity` export alongside the already counted
query. All 2,048 inputs execute both source bodies; the setter produces both
selected fields, and the query observes them. Forty-word states include every
untouched instance. Separate four-vCPU native/eBPF KVM runs match, canonical
stock admission retains all three bodies, and M2's join succeeds. C++ proves
bounded writes to distinct owned storage while preserving the initialized
slot/table relation and original volatile effects. This is a scoped
explicit-index pair; current-CPU state, migration, allocation, concurrent
publication, RCU and user copies remain unfinished. V totals **18 admitted/
running configured-image source functions, eight traced and 33,600 paired cases**.

The [ordinary postorder inlining pilot](../../../experiments/v-verifier/TYPE-CLOSURE-TREE-INLINING.md)
admits the original `rb_first_postorder` algorithm inside its compiled owning
fixture and runs 256 paired inputs with complete forty-word states, zero
differences. Exact-object canonical admission also passes. The source
successor remains rejected at its parent/color mask. The unchanged coverage
checker excludes the inlined root, so the confirmed V totals above remain
18 functions and 33,600 paired cases; this diagnostic adds no headline count.

The [private parent-word continuation](../../../experiments/v-verifier/TYPE-CLOSURE-PRIVATE-PARENTS.md)
also admits/runs the full original `rb_next_postorder` algorithm inside its
owning fixture. C++ statically proves the decoded base for all four private
cells and all eight source stores, preserving each complete encoded word.
Another 256 paired inputs and forty-word states match native; exact-object
canonical admission passes. This completes two scoped tree diagnostics with
512 paired inputs, but the unchanged checker excludes both inlined roots.
Confirmed counts remain 18 functions and 33,600 paired cases. RCU, user-copy
closures and general shared-tree lifetime remain unproved.

The [expanded topology and word-observation continuation](../../../experiments/v-verifier/TYPE-CLOSURE-TREE-TOPOLOGIES.md)
executes both complete original postorder algorithms on 1,024 inputs each,
including successor descent into both sides of a deeper sibling subtree.
Four volatile full-word field observations survive in each final IR; all
8,192 equality flags and 2,048 complete return/post-state pairs match native
in separate four-vCPU KVM guests. Both exact objects pass canonical stock
admission. This corrects the earlier readonly flags, which LLVM folded to
constants. It adds zero confirmed coverage: both measured roots remain
inlined and no coverage replay is supplied. RCU and user-copy closures
remain open; the six written designs and confirmed type totals are unchanged.
