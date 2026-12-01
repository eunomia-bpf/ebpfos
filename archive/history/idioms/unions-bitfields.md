# Unions and bitfields

## Verifier-native form

Recover source-selected alternatives through exact BTF/LLVM storage paths
and live type versions. A struct embedded through a union can have an
enclosing read view; stock readonly casts accept struct/void IDs, not union
IDs. The untrusted view supplies no allocation, lifetime or write authority.

A storage layout does not select an active alternative. Pointer propagation
requires the discriminator, full pointer width, qualifiers and lifetime on
every path. Overlapping pointer/integer members cannot become guessed
pointers. Integer union reads preserve their storage-width bit patterns and
establish no pointer provenance. General scalar-union recovery is unproven.

Clang may already represent a complete small integer record argument as one
LLVM integer. The scalar argument buffer can carry that existing value when
the source record and physical integer widths agree (at most 64 bits), and
every member is integer, enum or another such record/array. Structs, unions
and bitfields retain their logical source descriptions on definitions and
extracted declarations; packet fields retain their original layouts. This
transports the same bits, including padding, without selecting a union member
or rewriting a field access. Pointer/float payloads, incomplete records and
multiword aggregates remain outside this rule. See
[the ABI result/CSV](../../../experiments/v-verifier/ALLOCATION-ABI-20261010.md).

For an existing whole-word integer argument or result, BTF describes that
physical scalar register while linking retains the logical record. Integer
union alternatives, bitfields and padding need no repacking. Struct fields
must stay within the word without overlap; pointer/float alternatives and
annotations remain excluded. [Register control/CSV](../../../experiments/v-verifier/REGISTER-RECORDS-20261010.md)
records separate native/eBPF KVM comparisons; Linux admission awaits WK.

An existing multiword integer aggregate result can use a compiler-owned
caller temporary. The compiler preserves its physical words, writes them
through an extra output parameter and reloads them at the call. Its BTF
prototype describes the exact byte extent with stock `arg:nonnull`; linking
retains both the source record and physical storage layout. Complete integer
records, arrays, unions and bitfields must match the actual allocation size
(at most 256 bytes), or end exactly at the final physical integer payload
before trailing allocation padding. A ten-byte `{i64,i16}` payload therefore
keeps its full sixteen-byte private result slot. Pointer/float payloads, escaping or exceptional calls,
musttail calls and incomplete descriptions keep their original ABI. This
storage supplies no authority over a kernel object. See the
[integer-result rule/CSV](../../../experiments/v-verifier/INTEGER-RESULT-ABI-20261010.md).

Native LLVM may already return such an integer record through a leading
`sret` pointer. When the exact source/result storage extent agrees, the pointer
is noncapturing and write-only, and direct calls retain the same result ABI,
make that compiler-owned result argument explicit for BPF. Keep its position,
all original stores and call operands; remove `sret` on both definitions and
calls. Physical BTF describes the sized byte array with `arg:nonnull`, while
linking retains the logical C result and physical storage layout. Source
parameter debug indices shift past the explicit output argument. Pointer/float
records and unresolved call graphs remain excluded. This is the same private
result-storage rule, not a kernel-object write contract.
[SRet rule/CSV](../../../experiments/v-verifier/INTEGER-SRET-ABI-20261010.md).

Native integer register fragments can span numeric union alternatives or
several adjacent fields. Recover their source offsets from actual entry
copies, or complete, consistent shift/truncate slices in SSA or debug
expressions. The physical register widths stay unchanged, and linking keeps
the complete logical record. Partial coverage, contradictory slices,
annotations, pointer and floating members remain excluded. This describes
existing integer values; it supplies no memory authority. The
[fragment rule/CSV](../../../experiments/v-verifier/INTEGER-RECORD-FRAGMENTS-20261010.md)
records scoped compilation and the representative differential control;
whole-image admission remains WK's measurement.

Bitfields retain source storage-unit loads, endian offsets, masks, shifts,
signedness and extensions. BTF and LLVM bitfield layouts must agree.
Preserve volatile widths and tearing; do not split atomic/packed loads.
Writes need equivalent read-modify-write, field ownership and synchronization.
For a private nonvolatile storage byte, retain each source
`(old & ~mask) | selected_bits` operation at that byte's width. Do not merge
successive updates across an input reload without proving it cannot alias
the updated bytes. Source volatile pointer/scalar stores retain their widths
and order; their presence does not establish synchronization for shared data.

For closed scalar writers, the source bitfield storage offset and integer
width also describe the required incoming writable bytes. Clip that unit to
the complete source object; exclude overlapping pointer, const or annotated
members. Keep every original load, mask and store, including volatile and
atomic ordering. This changes the stock memory argument contract, not field
ownership or the source synchronization protocol. Verified callers supply the
complete writable object; source layouts remain part of the linking ABI.

Clang can pass a by-value source record as separate pointer and scalar
registers. Exact debug fragments covering complete, non-overlapping source
fields describe those physical inputs before extraction and scalar argument
packing. The original record prototype remains part of component linking;
pointer fields retain their source pointee types. Partial or overlapping
fragments, unions, padding, bitfields and annotated or unidentified fields
remain unresolved. This changes debug descriptions, not executable accesses.

An optimized-away ordinary formal requires its undef/poison debug binding,
no executable uses, exact source/physical type and a complete source-ordered
mapping anchored by the surviving bindings. Preserve both logical signatures
and physical declaration types during extraction. See
[the split-record control/CSV](../../../experiments/v-verifier/FRAGMENT-ABI-20261010.md).

## Compiler and runtime responsibilities

C++ passes preserve alternative selection and distinguish raw bits from
pointer facts. libbpf's C API provides exact BTF offsets and widths. Owners
construct objects and implement transitions/updates through compiled
exports. The compiled runtime supplies typed linking and version migration;
machine instructions without BPF forms use single-opcode KOperations.
No special union-access service or verifier rule is proposed.

## Soundness and limits

Views preserve addresses and source storage bytes. Extraction preserves
width, offset and signedness. Transitions and updates preserve ordering,
lifetime and atomicity. Layout compatibility cannot validate an inactive
pointer alternative.

Padding/spanning accesses, packed/unaligned fields, partial pointers,
missing discriminants, atomics, alternative lifetimes and shared stores remain
obligations. A bitfield reader does not prove union pointer recovery;
clearing one verifier error does not prove a closure.

## Closure pilots

`tracefs_d_revalidate`, `rb_event_length` and `ring_buffer_event_length`
now have complete unsigned bitfield-read closure pilots. The two event
readers belong to the configured image but are outside the BusyBox trace.
The C++ LLVM/libbpf candidate
scan finds 49 functions with storage loads containing bitfields, not an
exhaustive count of selected fields. The `fpstate_reset` closure needs its
original configuration storage; `__tlb_gather_mmu` needs actual per-CPU
current-task state. Neither is claimed as a completed pilot.
`can_vma_merge_left`/`can_vma_merge_right` are the integer-union
pilots reported below, with actual fields and complete helper closures.
Containing a union/bitfield that a function never reads does not count.

`free_tail_page_prepare` remains a larger union/container candidate with
additional effects. Compare bytes, identities and state with the separate
native oracle. It has no paired closure proof yet.
[Status](../../../experiments/v-verifier/STATUS.md).

The [integer-union closure test](../../../experiments/v-verifier/TYPE-CLOSURE-UNIONS.md)
now compiles both `can_vma_merge_left` and `can_vma_merge_right`, including
their shared `is_mergeable_anon_vma` callee: **2 admitted / 2 running,
2,048 paired cases / zero differences** in four-vCPU KVM. The fixture
writes the integer alternative and the original bodies read its flag-struct
view, preserving all storage bits. It supplies private live objects through
direct calls; it requires no additional type rule. This proves the tested
integer-storage subset. Pointer-union provenance remains unproven. The
[bitfield closure test](../../../experiments/v-verifier/TYPE-CLOSURE-BITFIELDS.md)
adds **one admitted/running function, 1,024 paired cases, zero differences**:
an unsigned one-bit read from its original 32-bit storage unit, with
neighboring fields varied. This known-private-region subset needs no extra
type rule; signed/spanning/volatile/atomic extraction and updates remain
open. The [event-reader closure test](../../../experiments/v-verifier/TYPE-CLOSURE-EVENTS.md)
adds **two admitted/running functions, 16,384 paired cases, zero differences**,
preserving original five-/27-bit storage reads and flexible-tail lengths.
The fixture's complete private backing allocation supplies the real extent.
The existing C++ ABI/debug pass makes the helper's BTF visibility agree with
its private LLVM/ELF linkage; executable sections are unchanged from the
rejected global-BTF control. Public exports still need their own extent
contract, and these tests do not prove live ring-buffer publication. The
[container callback pilot](../../../experiments/v-verifier/TYPE-CLOSURE-CONTAINERS.md)
also preserves `vmap_area`'s active integer aggregate union through reads
and writes, with full-width state comparison; it does not decode its pointer
alternative.

## Flag unions and compiled callable identities

A complete compiled caller can construct the flag-array alternative of a
VMA's union. Its legacy `vm_flags` view reads the same eight bytes; preserve
all neighboring bits and the original protection-table lookup. A source
function's temporary flag mask is a separate private object, not a write
into that VMA. Non-LOCK x86 BTS/BTR/BTC on aligned unescaped private stack
storage can become explicit BPF load/bit-operation/store sequences with the
source compiler barriers. Signed bit-string indices retain their word offset
and bit position. LOCKed or shared updates need different synchronization
contracts and are excluded.

The C++ lifter must retain its private-address fact across consecutive
updates. LLVM conservatively calls a volatile memory-address use capture.
The pilot therefore tracks only load/store instructions it just emitted for
already-proved private updates; their address operands do not publish the
pointer. It excludes those uses in the next capture query while leaving
volatility and barriers intact in emitted IR. Source volatile accesses,
pointer publication, unknown calls, unaligned storage and LOCK prefixes
remain conservative. It trusts no metadata label and changes no verifier
rule or budget. This corrects the observed second-update failure, not a
whole-kernel privacy or synchronization analysis.

An ops-field presence test uses an actual compiled export with the declared
function-pointer prototype. Its private stack store/load retains the stock
function-pointer kind through the source calls. A nonzero scalar is not a
replacement function identity. This representation needs no L1 cast or native
registration. Presence alone proves neither calling through the ops table nor
publication/rebinding or old-code lifetime.

The [VMA closure pilot](../../../experiments/v-verifier/TYPE-CLOSURE-VMA-NOTIFY.md)
admits and runs `vma_wants_writenotify`, `vma_needs_dirty_tracking` and their
complete shared `vma_fs_can_writeback` body, with all six program bodies
retained in BTF. Two separate four-vCPU execution guests compare **4,096
returns and forty-word states, zero differences**; exact-object canonical
stock admission and source/body/execution join succeed. The driver supplies
whole 192-byte VMAs and 112-byte ops objects, NULL or an actual readonly file,
and NULL/empty/page-callback/pfn-callback profiles. Its compiled callback is
also directly exercised; the source predicates only inspect its identity.
Original source globals and all source algorithms remain compiled.

The readonly file's mapping is NULL. Inode/superblock/backing-device graphs,
filesystem dirty-page behavior, real fault callback invocation, concurrent
MM lifetime, inactive pointer-union alternatives and standalone public
exports remain unproven. This adds three configured-image source functions
and one BusyBox-traced function; it does not mark union idioms generally
handled. There are now eight distinct V union/bitfield source functions
admitted/running in their recorded caller contexts.

## Private byte updates and source initialization

The [update closure test](../../../experiments/v-verifier/TYPE-CLOSURE-BITFIELD-UPDATES.md)
adds the complete original `alps_decode_buttons_v3`: **4,352 paired cases,
zero return/state differences**, with its named body retained in stock
execution and canonical admission. Six source byte updates preserve the two
untouched low bits, neighboring fields and padding. Two hundred fifty-six
inputs alias the packet read to the updated byte; the original six rereads
and six stores remain. A single aggregate mask against the initial byte
would change those results. There are now **nine confirmed V union/bitfield
source functions** in their recorded private caller contexts.

The same report proves the original `kset_init` constructor after ordinary
LLVM inlining: **1,024 paired cases, zero differences**. It creates its own
two empty lists, retains its volatile pointer/counter stores, updates four
lifecycle bits and preserves the suppression bit and padding. Sixteen actual
volatile byte loads and ten volatile pointer loads observe post-state.
The named-callee control rejects cross-frame stack-pointer stores; no
verifier restriction is relaxed. The inlined constructor passes canonical
admission but remains diagnostic under the unchanged coverage join.
It adds no confirmed function, shared-write authority or lifetime protocol.

The configured-image storage diagnostic now includes **596 store sites in
297 functions**; loads and stores together touch bitfield-containing storage
in 744 functions. These are source candidate overlaps, not an exhaustive
union/bitfield census or handled-function counts. Signed/spanning/packed
fields, atomic/shared updates and pointer alternatives remain open.

## Source-created private pointer alternative

The [dynamic-pointer descriptor closure](../../../experiments/v-verifier/TYPE-CLOSURE-DYNPTR.md)
admits/runs the complete original `bpf_dynptr_init`, `bpf_dynptr_set_rdonly`,
`bpf_dynptr_adjust` and `bpf_dynptr_data`: **2,048 paired returns and
forty-word states, zero differences**, in separate four-vCPU native/eBPF
KVM guests. Exact-object canonical admission retains all six bodies, and
the unchanged source/body/execution checker accepts the evidence.

The source constructor creates the actual pointer union's LOCAL `data`
alternative, its discriminator, offset and size. Full-width pointer storage
and the source's integer-shaped wrapper ABI retain the stock map-value
capability. Source transitions preserve the discriminator and read-only
flag, with original bounds checks and fault-free descriptor errors.
The driver reads the unchanged actual backing pointer and observes all
64 backing bytes. Returned adjusted views are observed by identity only.

The returned-access control rejects: reloading the upper 32-bit offset from
a stack slot loses its bound, so the returned pointer cannot be dereferenced.
This remains an explicit compiler obligation. Layout alone cannot restore
that scalar bound or its relation to the allocation's extent; no runtime
guard is added to obtain admission. Neither source API read-only flags nor
private backing storage prove shared write authority, resource lifetime or
stock verifier-owned dynamic-pointer kinds. Other union alternatives and
standalone public exports remain open. No L1 operation is required here.

There are now **thirteen confirmed V union/bitfield source functions** in
their recorded caller contexts. Two of these four exports were already
proved in U's closures; only the adjuster and data query are new across
workstreams. This is a scoped pointer-alternative pilot, not general union recovery.

## Private scalar reload bounds: full-window pilot

The descriptor control preserves its pointer but loses the scalar offset's
bound. Keep every original load/store width, layout, branch and named body.
For a closed private direct-call graph, make a disposable compiler-analysis
copy, inline its direct callees and let ordinary LLVM SROA promote private
scalar storage to SSA. Observe each original simple integer load in every
reachable copied context, using analysis-only markers. Intersect LLVM
KnownBits and LazyValueInfo facts across those contexts. Restore proven zero
bits to the original load as an identity mask: if a bit is statically zero
on every defined execution, clearing it preserves the exact value. No
runtime test chooses success or fallback. No analysis marker is emitted.

In the proof copy only, volatile reads of unescaped ordinary private allocas
may be treated as observations that cannot modify the slot, enabling scalar
promotion. Emitted volatile reads, stores and atomic accesses stay intact.
Public entries, address-taken or unknown callers, recursive call graphs,
undefined scalar evidence and loads without a proved common fact are
excluded. No wider physical store is introduced, so neighboring fields and
source field-write authority are preserved. The compiled runtime and L1
provide no new operation for this rule.

Independent zero-bit bounds do not establish an offset/extent relation.
The compiler also follows actual dominating unsigned comparisons and
nonwrapping affine arithmetic in the promoted analysis copy. It preserves
correlation through redundant scalar masks, matching PHIs and source-refined
selects. Thus `start <= end <= size`, with `size = 64 - base`, establishes
`base + start <= 64`. Unsupported expressions, wrapping arithmetic and
analysis overflow leave conservative bounds. Every copied load context
contributes to the common bound; a private export is never specialized from
only one of its callers.

When the exact common bound is tighter than its zero-bit mask, the emitted
load uses `value % (maximum + 1)`. The remainder is an identity on all
source-proven values, and exposes the exact scalar range to the stock
verifier without a runtime branch or admission test. Source storage bytes,
widths and volatile observations remain intact. The verifier still checks
all named source bodies. This rule supplies scalar facts only: pointer
provenance, ownership, readonly permission, RCU state and public entry
contracts require their own source evidence.

The [full-window pilot](../../../experiments/v-verifier/TYPE-CLOSURE-DYNPTR-ACCESS.md)
retains the original 64-byte backing and logical `64 - base` window. All
four complete source exports admit; 2,048 paired KVM cases match the separate
native source oracle, including 448 actual adjusted-view byte reads. This
establishes the private LOCAL descriptor subset, not general dynamic-pointer
kinds or independently callable public exports.
