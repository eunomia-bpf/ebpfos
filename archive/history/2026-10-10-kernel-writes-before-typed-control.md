# Historical record before the typed-memory control

The active rule and current result are in [the idiom](../idioms/kernel-writes.md).
This preserves the earlier scope and failed attempts; it is not a rollout rule.

# Kernel field and global writes

Complete integer and enum output pointees can retain their source BTF type
with a stock writable-memory `arg:nonnull` contract. The compiler requires
only constant-offset integer accesses within that pointee, and at
least one write operation. Writes may be conditional; their branches remain. NULL tests,
escapes, const pointees and source tags prevent this rule. Atomic operations
keep their width, alignment, volatility, synchronization scope and ordering. This is a
caller requirement, not an LLVM nonnull inference: every incoming compiled
call must statically supply a non-null object; the stock verifier checks its
actual extent, writability and initialization. Instructions, access widths,
volatile ordering and source linking types stay unchanged. Unsupported callers
remain rejected rather than receiving a runtime guard or invented storage.
This ABI also requires the object on paths that perform no write: a source-valid
NULL call on such a path is outside this compiled interface and is rejected.

An optional record writer instead retains stock writable `MEM_OR_NULL` BTF
when the original argument explicitly observes NULL and its complete access
graph meets the same source-field checks. It may select a defined mutable
static default of the identical source type and extent at offset zero. Keep
the NULL choice and all instructions; add no LLVM nonnull fact or ownership.
Stock verification checks actual writable extent at calls and proves each
original store safe. Const or annotated storage, escapes, interior NULL tests
and pointee writes grant no optional contract. This rule requires no L1 change.

The same contract follows a scalar member passed to a defined, non-interposable
writer. The compiler checks the callee's complete scalar access graph and
requires its exact extent to fit mutable scalar storage in the enclosing
source record. Pointer slots, padding, const or tagged fields and optional
outputs grant no such view. Preparation retains the required record extent
when extraction removes callee bodies. The static call check follows constant
in-bounds member addresses within an incoming non-null object's declared
extent; the stock verifier still checks the actual callee range. Source
signatures, calls, instructions and LLVM null-pointer semantics remain.

An extracted declaration can retain its required scalar or record writer
extent. Callers propagate that incoming requirement only through a complete
scalar object or an enclosing record's mutable scalar span. It supplies no
callee effects, field identity or pointer authority. Unknown or interposable
declarations, optional interfaces and uncovered storage remain excluded;
the actual callee and calls still require stock verification.

Complete source pointer slots can also supply opaque numeric reads or receive
full-width NULL stores, zero fills and copies of loaded address representations.
For copies, every use of the loaded value must stay within comparisons,
offsets, integer observations or complete unowned output slots. Retain the
required output extent before lowering reads to ordinary scalar-returning
global functions. Incoming capabilities, atomic copies, partial or qualified
slots and escaping loaded values grant no copy contract. Their exact layout grants no pointee
access, native identity or reference ownership; erasure does not discharge
the caller's reference obligations. Partial slots, mixed unions, const and
tagged storage remain excluded. Original accesses and source linking types
remain; verified callers provide the entire non-null writable object.

A source cast may store literal pointer markers into declared numeric opaque
storage. Require a full pointer-width store covered by mutable scalar fields
and the existing literal-value proof. Keep the original store, including
volatility. Dynamic integers, live addresses, owned or const storage, partial
coverage and atomic stores grant no such contract. The marker supplies no
dereference or ownership authority; actual calls and accesses remain stock
verifier checks.


A pointer-valued XCHG can use an eight-byte integer XCHG when its destination
is a complete mutable unowned slot and both input and old-result uses remain
representation-only. Preserve alignment, volatility, sync scope and ordering;
there is no acquire/release ownership operation. Closed incoming address bits
use the existing caller-owned argument packet even for short signatures, with
the logical source prototype retained. Stock verification still checks the
actual writable extent; loaded addresses, annotated inputs and pointee escapes
are excluded. This equivalence requires integral 64-bit pointers.

A union interval can supply mutable scalar bytes when every declared
alternative covers that same interval with scalar storage. Other bytes in
those alternatives may contain pointers; they grant no additional access.
This needs no active-member assumption. Overlapping pointer, const, tagged,
bitfield, floating or incomplete views remain excluded. Keep the original
record extent, scalar access width, masks, volatility, atomic ordering and
source linking types; incoming callers still supply the complete non-null
writable object under the stock verifier.

A bounded record writer may also read an unowned pointer field whose complete
use graph contains only nested reads. Establish the original record extent
before outlining the slot load and its downstream reads through ordinary
integer-returning globals. The incoming object stays writable within its
original bounds; loaded addresses acquire no writable extent or pointer
identity. Pointee writes, atomics, unknown calls, escapes, optional root objects
and qualified slots remain excluded. Preserve NULL branches, load widths,
alignment, volatility, scalar writes and source linking types.

Fixed-size memcpy, memmove and memset accesses through mutable scalar or void
buffer arguments contribute their entire byte interval to the required
writable extent. Only destinations establish a writer; reads also contribute
to its required range. The original intrinsic, overlap behavior, fill value,
volatility and source signature remain. Dynamic or zero lengths, negative
offsets, optional buffers, const storage and pointer-slot pointees grant no
such contract. Callers must supply the actual non-null writable range; stock
verification still checks source initialization and every access. No LLVM
nonnull fact, runtime guard or storage is introduced.

Bounded GEP indices also contribute their complete offset interval. LLVM
constant ranges, known bits and existing control-flow guards enclose every
possible signed offset; overflow and unknown ranges grant no contract. Record
views require declared mutable scalar coverage throughout the interval;
mixed pointer storage and its padding remain excluded. Source indices, guards,
loads, stores and atomic ordering remain. Callers still supply the complete
non-null writable range, including on paths without a write; this adds no LLVM
nonnull inference or verifier bound.

Acyclic PHI/select addresses may join bounded views of the same incoming
record. Enclose every alternative's byte offset and require mutable scalar
coverage of the complete accessed interval. NULL arms, distinct objects,
loaded/integer addresses, overflow and cyclic joins grant no contract.
Branches and accesses remain unchanged; the caller supplies the same complete
writable extent, without gaining pointee or reference authority.

LLVM ScalarEvolution also encloses induction indices in the original loops.
For NULL clearing, fixed within-record links or unowned address-representation
copies, variable destinations must
preserve eight-byte slot boundaries and every possible slot must be declared
mutable pointer storage. Scalar gaps, partial slots and unknown ranges fail.
Numeric slot reads may use the same bounded sequences; pointee-read graphs
retain the fixed-slot rule and independent read checks. Every copied value's
uses must remain closed, and const, annotated or owned slots stay excluded.
This proves storage coverage, not hardware alignment, ownership or permission
to follow a stored pointer. Loops, indices, stores and caller reference
obligations remain unchanged; the stock verifier checks the real body.

Cross-record constructors close the address-use graph of every connected
incoming object together. Fixed numeric fills, bitfield storage, coalesced
numeric accesses and lifted KOperations with decoded scalar footprints may
participate in that graph. Each object still requires its own complete writable
extent; unknown calls, pointer-slot atomics, padding, owned fields and following
saved links refuse the contract. Original operations and ordering stay intact;
saving an address neither transfers ownership nor grants access through it.
`tlb_gather_mmu_fullmm` is the targeted canonical stock admission and separate
native/eBPF differential example; whole-image attribution awaits WK.

Copy-only SSA choices may combine incoming in-object addresses, loaded unowned
address representations and literals. Close every connected record's graph;
do not follow a joined value or let it escape. A NULL-sensitive sibling keeps
its source optional memory contract. This admits `rcu_cblist_flush_enqueue`
without changing its 21 BPF instruction slots. Its separate native/eBPF KVM
differential covers empty and nonempty lists and both callback choices;
whole-image attribution awaits WK.

Explicit pointer-to-integer observations may store their numeric result in
proved mutable scalar bytes of the same record. Follow every numeric use;
reconstructed addresses, unknown escapes, atomic stores and pointer-slot
overwrites grant no contract. Preserve the conversion and all original
instructions. Stored bits grant no pointee, lifetime or reference authority;
the stock verifier still checks later consumers and the caller's full extent.

A source `btf_type_tag("user")` address may be copied as a full integer word
into a mutable slot with the exact same logical user-pointer type. Close every
input use: copies and numeric observations only, with no dereference, reference
transfer or unknown escape. Preserve the user tag in the logical export while
carrying the physical word in caller-owned argument storage. Kernel/RCU domain
crossings, owned or const slots, unions and partial stores remain excluded.
The original null comparisons, store alignment and volatility are preserved;
the stock checker still checks the complete writable record and every call.

## Linear FIFO tail outputs: pilot design

Link the original `__kfifo_out_linear` and `__kfifo_out_linear_r` exports
with the existing complete record constructor/producer/consumer closure.
Both write one caller-owned four-byte tail cell when it is supplied. The
ordinary export reports a masked physical offset, including on an empty
queue; the record export returns early on an empty queue without touching
the tail and otherwise reports the **unmasked** cursor plus header size.
Preserve those distinctions and the source's optional-pointer branches.

The existing C++ write analysis declares the source unsigned-integer buffer
write at offset zero and width four. It establishes neither a new allocation
nor ownership. The verified caller supplies the actual live stack cell;
static source subprograms are checked in that context. The descriptor and
borrowed backing storage come from the original constructor, with the
existing complete producer and consumers maintaining the record protocol.
No source body, loop, barrier or signature is replaced. L1 needs no new
primitive for this private context. Generic source BTF, ordinary linking and
the existing compiler passes supply the representation.

Exercise both optional-pointer branches before consumption, after peek and
after draining, comparing every tail, result, guard and the unchanged
descriptor/backing observations in separate four-vCPU native/BPF guests.
The ordinary export is deliberately applied to the underlying encoded byte
queue; its extent includes record headers. The record export's result alone
does not grant a contiguous physical view of that length: payload may wrap.
Do not turn this into permission to dereference an unmasked physical offset.
The test does not claim shared publication, DMA, allocation/free, locking,
arbitrary sizes or cross-component pointer lifetime.

Admission and execution results are recorded in
[`KFIFO-LINEAR-CLOSURES.md`](../archive/experiments/u-imports/KFIFO-LINEAR-CLOSURES.md).

Status: sixty-six scoped private write/descriptor/consumer source bodies pass,
including the two inlined queue-body diagnostics; general shared-object
write authority remains unproven. [Architecture](../../docs/design.md).

## Key rotation in a private source-data instance

The original `crng_fast_key_erasure` closure constructs a ChaCha state,
calls the compiled block/permutation pair, replaces the source key, copies
at most 32 output bytes and explicitly wipes its private first-block storage.
The saved LTO body specializes the key to `base_crng` and removes that formal;
the image has no FUNC BTF record for this body. Keep this original signature
and every source instruction. Direct parameter debug origins select source
BTF layouts for the remaining state/output pointers, with complete layout
and scalar checks. Ambiguous or missing origins remain unresolved. These
declarations supply no lifetime, bounds, ownership or verifier trust.

Retain the source global definition/initializer through C++ linking. Its
48-byte record contains an untouched lock union: global storage agreement
checks that region's original extent without interpreting a member. Every
written byte must still resolve outside that union to an exact source field;
accesses requiring a union view remain refused. Emit the fixture declaration
with libbpf's BTF printer, preserving field offsets and padding.

The compiled fixture owns a private global instance and output/state storage.
It rotates twice, with complementary lengths0–32; one selection uses a
separate output, the other the source-recommended state-key overlap. All
intermediate/final state and key bytes, output storage, untouched generation/
lock/padding bytes and guards are observed. Source stack wipes and empty
compiler barriers remain, but the fixture does not inspect expired stack
frames or prove a general secret-erasure property. No new L1 service is used.

Three original bodies are stock admitted and run in separate four-vCPU KVM
arms on1,024 identical pairs; an independent scalar ChaCha20 review agrees
with all40,960 reported words. The first fixture's branch-heavy byte checks
hit the unchanged stock budget. XOR difference observations preserve those
checks while reducing verifier paths; the source bodies are unchanged.
Shared RNG locks, entropy acquisition, per-CPU state, public entry contexts
and arbitrary lengths remain open.
[Result](../archive/experiments/u-imports/KEY-ERASURE-CLOSURES.md).

## Packed bitfield writes

Keep each original read, masked update and physical store. The C++ source
write analysis recognizes `(current & keep) | bits`, clearing with AND, and
constant setting with OR. LLVM known bits must establish that inserted bits
cannot change the kept region. `current` must come from the same storage in
the same block, with no intervening possible write. This local condition
does not establish synchronization against another CPU.

The changed mask must cover exactly complete named integer bitfields in the
source BTF struct, including nested by-value structs. Record their names,
bit offsets and widths separately from the physical store offset/width in
`ebpfos.source.write.bitfields`. Do not turn a one-bit change into permission
to change its whole byte. The stock verifier still checks the unchanged byte
access against the caller's actual allocation. Source bit declarations
survive ordinary LLVM inlining on the original writes.

The rule emits metadata only: no new read/store, branch, mask, bounds guard,
primitive or permission. Little-endian nonvolatile, nonatomic storage of at
most 64 bits is supported. Partial fields, padding, unions, arrays, unrelated
old values, unknown intervening writes and unproved inserted bits stay
refused. Shared packed storage additionally needs the source synchronization
protocol; preserving an old neighboring bit does not protect it from a
concurrent writer. L1 provides no new service for this private subset.

Pilot the complete original `alps_decode_pinnacle` and
`alps_decode_rushmore` closures, including `alps_decode_buttons_v3`. The
compiled caller owns the 40-byte BTF record and packet storage; both decoders
run in both orders. Half the inputs alias the packet to bytes33–38 of the
record, including flag storage at36. All initial flag bytes, intermediate
and final record bytes, independent packet storage and guards are observed.
Three original bodies compile, pass stock admission and run in separate
four-vCPU KVM arms on 1,024 identical pairs, with fresh canonical admission.
Two bodies are new configured-image proofs; the button decoder repeats V's
earlier proof. This is packet decoding, not mouse-device construction,
ownership transfer, shared field authority or full driver operation.
[Result and reproduction](../archive/experiments/u-imports/MASKED-WRITE-CLOSURES.md).

## Flexible bitmap tail and accounting closure

The complete original `pcpu_chunk_populated` and `pcpu_chunk_depopulated`
call the compiled `__bitmap_set`/`__bitmap_clear` exports, then update two
chunk members and two source globals. C++ linking retains the original global
definitions and initializers; BTF/source analysis declares the unchanged
four-byte member stores, eight/four-byte global stores and symbolic bitmap
stores. No declaration infers the allocation size of the zero-length tail.
The compiled caller owns the actual extended allocation; the stock verifier
checks the bitmap access against its available storage through both calls.
No page allocator, native import, synchronization service or accessor is added.

The pilot owns a 128-byte source-layout chunk in 160 bytes of storage, with
the source bitmap beginning at byte120. Four words fit, including the source
layout's trailing padding; all 160 bytes, guards and intermediate/final
counters are observed. Initial population counts agree with the initial
zero/all-one bitmap. Populate/depopulate and the inverse order restore both
the bitmap and the counters; isolated chunks leave the global empty-page
counter unchanged. All four bodies are loaded FUNC BTF records and pass a
fresh canonical stock load. Separate four-vCPU KVM arms match 1,024 pairs.
[Result](../archive/experiments/u-imports/POPULATION-CLOSURES.md).

This is bookkeeping in a private, unreserved, single-caller context. The
source reserved-chunk comparison remains, but the fixture retains the NULL
initializer and does not exercise equality. Page population/depopulation,
real chunk construction, lock ownership, concurrent global accounting and
shared field authority remain open. Source lockdep assertions are absent in
the configured IR; that absence proves no held lock. The source memory and
guards are real fixture storage, not a per-call copy or staged writeback.

## Verifier-native form

Keep the original stores and their addresses, widths, volatility, ordering
and branches. A compiled caller supplies a writable allocation whose extent
and lifetime the stock verifier already knows. Verify the source member as a
static BPF subprogram in that caller context when its independent global
signature loses those facts. This preserves the actual pointer; it creates
no caller adapter, cast authority, copied object or staged writeback.

Private stack/global storage is the first supported subset. An independently
verified global may otherwise receive `mem_or_null`, or a kernel BTF pointer
that is not writable. A record name or source-field declaration changes
neither state. Unknown addresses, readonly/untrusted pointers, nullable
pointers without a source-established check, and unproved allocation or
lifetime cannot be upgraded.

The inode byte-accounting pilot links the original `inode_set_bytes`,
`__inode_add_bytes` and `__inode_sub_bytes` bodies in a caller that owns an
unpublished source-layout inode. The source setter constructs both numeric
fields. Keep the eight-byte block stores and two-byte remainder stores,
including carry/borrow branches and arithmetic shifts. Actual bounded caller
storage, rather than a declared field name, makes these stores writable.
Both operation orders restore the initial state; separate native/eBPF
four-vCPU guests compare intermediate/full post-state, every untouched inode
byte and guards on 1,024 cases. All three complete bodies are stock admitted.
[Result and reproduction](../archive/experiments/u-imports/INODE-COUNT-CLOSURES.md).
This does not prove shared inode locking, object lifetime or ownership.
The locking getter's separate closure is not admitted by this pilot.

The file-mode pilot links `nonseekable_open`, `stream_open` and
`shmem_file_open` unchanged into the owner of a private inode/file pair.
The stock verifier follows the actual writable allocation into their original
four-byte `f_mode` stores. Both operation orders, intermediate modes and the
original large-file error path match across 1,024 separate native/eBPF KVM
cases; every unrelated byte stays unchanged. All three complete bodies pass
canonical stock admission. This does not establish live file lifetime,
shared authority or valid arbitrary stream-file states.
[Result](../archive/experiments/u-imports/FILE-MODE-CLOSURES.md).

## Compiler and compiled runtime

### Private self-pointer construction: pilot design

Keep a source store of a pointer to a statically selected subobject of a
typed argument. Require a chain of constant, in-bounds, default-address-space
GEPs, a nonnegative offset inside the argument's exact BTF object, and a
complete BTF subobject whose type matches the destination pointer field.
Never recover an integer address, adjacent object, one-past pointer, dynamic
index or ambiguous union projection. Record both the source argument and
subobject offset; keep the actual pointer SSA value and store unchanged.
The stock verifier follows the real allocation, offset and lifetime through
the compiled call. These records give no ownership, escape or lifetime grant.
Reports for modules with projections add `pointer_offset`; older contracts
without projections keep their existing format.

A separate initialization footprint may describe a complete numeric union
representation written with constant zero. Every recursive union/record/array
member must contain only numeric leaves, including numeric bitfields; pointer
representations are excluded. The write must cover the entire union storage,
be ordinary rather than atomic, and remain unchanged. Record that storage
as `<zero-storage>`, not as overlapping independent field writes. This is
only an all-zero representation write: it interprets no active union member,
permits no subsequent union read and proves no lock state or exclusion.
Nonzero, partial, pointer-bearing and atomic union writes remain unsupported.

The first candidates are the complete original `__init_waitqueue_head` and
`__init_swait_queue_head` closures. A compiled fixture owns their unpublished
objects; each constructor initializes the lock word and both list links.
Check each link against its actual self-address before reporting a normalized
offset, then dereference it to test that the stock verifier retained pointer
identity. Compare the lock word, untouched padding, all object bytes and
guards against native source run separately in four-vCPU KVM. This establishes
private construction only. L1 supplies no new primitive. Lock acquisition,
release, IRQ context, shared publication and ownership transfer remain open;
neither candidate counts until canonical admission and execution succeed.

The first stock load rejects a self-pointer spill into the caller's stack
frame even though the pointed-to allocation belongs to that caller. The
compiler placement form for this subset therefore inlines the complete
constructor at a direct call whose affected argument is an actual caller
alloca. Select it structurally from a pointer store with source and destination
derived from the same formal argument and an exact source-write borrow
record. Use LLVM's ordinary IR inliner, without deleting source operations or
changing bytecode. The stock verifier then checks the allocation, GEP, spill
and dereference in one frame. No recursive or externally defined target is
inlined by this rule. Source debug attribution records the surviving inlined
body. LLVM inlining legality is checked. A `noinline` placement hint does not
prevent this required placement: the component linker adds that hint to retain
source members before idiom lowering. It grants no semantic or pointer contract.
Admission evidence must show its containing function in loaded BTF.
The inliner retains the original function's field declaration on its cloned
writes, with explicit source-function identity and original parameter indices.
This is caller-context admission, not an independent constructor signature
proof or permission to return an escaping stack pointer.

Result: both complete source constructors compile, pass stock canonical
admission in their compiled allocating caller, and run in separate four-vCPU
native/BPF guests on 1,024 paired cases with zero differences. Their original
lock-zero stores and volatile self-pointer stores survive. Loaded BTF records
the containing driver; surviving instruction attribution records both inlined
source bodies. No separate constructor JIT subprogram is claimed. Canonical
admission analyzes 6,430 instructions under unchanged stock limits. Eighteen
subobject/zero-storage controls, eight placement controls, 76 prior write
controls and eleven global-write controls pass. Lock acquisition, ownership
transfer, shared authority and arbitrary entry-context admission remain open.
[Evidence and reproduction](../archive/experiments/u-imports/QUEUE-INIT-CLOSURES.md).

### Defined source globals: pilot design

A source global with a unique matching-image BTF `VAR` and an actual IR
initializer may retain its original writes. Require structural agreement
between its LLVM storage and the BTF layout, then enumerate complete scalar
leaves at each statically established offset. Record the global's identity
separately from argument fields. Preserve stores, atomics, volatility and
ordering. External, thread-local, externally initialized, ambiguous or
incompatible storage receives no contract. This describes the source write
set; it grants no shared-field authority, exclusion or lifetime.

The load-accounting pilot will link the original `do_timer` and
`calc_global_load` bodies with their original data definitions. Their private
test instance must retain one storage location for linker-declared data
aliases: an unresolved data declaration may use an initialized IR definition
only when the matching linker map places both at exactly the same address,
there is exactly one compatible definition, and their LLVM storage types and
address spaces agree. No function import, native address or runtime lookup is
introduced. Different addresses, ambiguous storage and size-only matches
remain unresolved. The compiled driver owns this isolated data instance;
stock admission still checks each actual access. Separate native/BPF guests
will compare update/no-update paths and the complete small global post-state.
No shared scheduler state, timer interrupt, locking or concurrent publication
is established by this private-instance experiment.

Both original bodies now compile, pass fresh canonical stock admission and
run in separate four-vCPU native/BPF guests: 1,024 paired cases, zero
differences. Each call order covers zero/one/two update paths; 256 cases
wrap the clock and 224 have negative active counts. All 48 bytes of the four
source globals are compared after both calls, plus intermediate observations.
The exact original `jiffies_64` definition supplies both clock names; the
object has no undefined symbol. L1 provides no new operation for this private
subset. Five original global stores are recorded in
`ebpfos.source.write.globals` with the actual global value and exact leaf
offset/width. The report uses `type=global` and `argument=-1`; argument-field
and private-stack records retain their existing formats. Global writes that
need pointer publication, union interpretation or dynamic extents remain
unsupported. [Result and reproducer](../archive/experiments/u-imports/GLOBAL-LOAD-CLOSURES.md).

The C++ [write analysis](../../tools/componentizer/idioms/write_contract.cpp)
derives each function's scalar write set from LLVM stores and matching source
BTF. It records argument, enclosing type, member, byte offset and width in
`ebpfos.source.write.fields` and a build report. Layouts come from each
function's exact BTF prototype, not a first matching record name. Fixture
declarations also select read-only argument layouts from exact prototypes;
unused IR arguments do not override those accessed layouts. Conflicting used
read/write layouts and ambiguous unknown prototypes still fail. These
declarations replace no instructions and grant no pointer authority. It refuses
ambiguous function names or conflicting accessed layouts, partial-field or
unproved dynamic stores and general pointer publication. Complete default-address-space
NULL stores, constant integer zero stores and zero memset spans may also cover
complete BTF pointer leaves on the matching 64-bit Linux/BPF layout. Their
report entries carry `pointer_clear=1`; the original operations remain intact.
Partial pointer clears, memcpy of pointer representations and pointer atomics
remain refused. Direct, prototype-compatible pointer arguments and the bounded
subobject pointers above have the private-borrow form; other nonzero pointer
writes remain refused.
Naturally aligned 32/64-bit
integer atomic stores, RMWs and compare-and-exchanges retain their original
IR memory orders and conditional results and record the same exact scalar
field footprint. Narrow/unaligned atomics and directly pointer-derived atomic
values are refused. Atomic writes create no owned references or synchronization
guards. The report is a source contract, **not** a
stock-verifier permission grant or an implemented shared-object authority table.

Equivalent recursive BTF records retained by separate source compilation units
are deduplicated with libbpf's standard structural algorithm before selection.
Distinct layouts still fail the existing ambiguity checks. A requested fixture
record may also be selected through exact source-argument member types,
following by-value layout and at most one pointer hop. It cannot select an
unrelated duplicate tag or search an arbitrary object graph for a usable
record. These rules describe source storage; they grant no pointer permission.

An ordinary integer store may span several adjacent integer fields when LLVM
coalesces a source structure assignment. The analysis recursively enumerates
exactly the complete BTF integer/enum leaves covered by that byte interval,
including array indices and nested records. Every byte must belong to a
complete leaf: padding, partial fields, uncontracted pointer writes and
interpreted unions/bitfields remain
refused. Fixed memcpy/memset intervals over records use the same rule. The
original store or intrinsic, alignment, volatility and source order remain
intact; only the source-write description gains multiple field entries.
Zero-length BTF layout markers cover no bytes and are skipped.
An atomic write must still cover one field, since it is one indivisible source
operation. No wider pointer permissions or ownership follow from enumerating
the constituent fields.

### Locked global counter update: pilot design

The load-accounting closure's original `calc_global_load_tick` adds a numeric
delta to `calc_load_tasks` using x86 `LOCK ADD`. LLVM MC must decode one
32/64-bit locked memory arithmetic instruction, with matching output/input
addresses, matching integer element types, source memory clobber, unused
flags and proven natural alignment. Lower it to one sequentially consistent
LLVM atomic RMW, preserving compiler barriers before and after the operation.
Never split the locked operation into an ordinary load and store. Unknown
alignment, segment overrides, unsupported prefixes or flag outputs remain
unresolved in this rule. Integer operand constraints grant no permission to
write pointer fields; the separate source/BTF write contract still applies.

For ordinary coherent RAM, both operations update one naturally aligned
word indivisibly, with identical arithmetic modulo the word width. Sequential
consistency preserves the source locked instruction's ordering; the two
compiler barriers preserve its full memory clobber. ADD/SUB/OR/INC/DEC share
this numeric rule. This argument excludes MMIO and device ordering, which
need their own typed KOperations and admission evidence.

The source object has one numeric leaf and the stock verifier must track
actual writable storage. The compiled driver owns a private source-layout
run queue and the isolated globals already used by the timer/average pilot.
It runs the original tick export, then its timer/average consumers in both
orders, comparing the entire global state, affected run-queue leaves, every
unrelated run-queue byte and guards against the separately run native source. This
tests a numeric atomic effect, not acquisition/release of a lock, scheduler
ownership or correct hardware interrupt context. Those protocols remain open.

The three source bodies (`calc_global_load_tick`, `do_timer`,
`calc_global_load`) compile, pass fresh canonical stock admission together
and run: 1,024 paired cases in separate four-vCPU guests, zero differences.
The 2,944-byte queue is private fixture storage, with every unrelated word
checked and the remaining half-word/padding checked separately. No pointer
cell is assigned a fabricated kernel address. The original tick contributes
one new source proof; its two consumers repeat previously admitted bodies.
The real-function evidence covers LOCK ADD64, not every opcode accepted by
the numeric rule. Ten opcode/width combinations pass host differential and
atomic-sum controls; those controls are diagnostics, not guest/SMP proofs.
The canonical verifier analyzes 16,452 instructions (unchanged 1,000,000
limit), retaining all three source bodies and the driver in loaded BTF.
L1 adds no operation for this private RAM subset. Shared global authority,
run-queue construction/lifetime and scheduler locking are still unproven.
[Result and reproduction](../archive/experiments/u-imports/LOAD-TICK-CLOSURES.md).

### Folding and exporting the same private instance: pilot design

Link the original `calc_load_fold_active` and `get_avenrun` exports with the
tick/timer/average closure. Folding changes the exact `rq.calc_load_active`
leaf and returns its numeric delta; it grants no reference or lock. The load
export writes three eight-byte caller-owned buffer elements, whose complete
extent, alignment and lifetime must be proved by the compiled caller.
Retain its original offset addition and shift. The fixture supplies every
defined shift count (0–63); it does not add a source guard or admit undefined
shift inputs. The globals remain the same compiled objects used by the
source producers and consumers.

The fixture calls folding twice with opposite adjustments, then the
tick/timer/average exports in both orders, and obtains the exported load array
through `get_avenrun`. Include the original `calc_load_n` export as the
numeric consumer: its power/rounding loop stays compiled, with zero, small
and single-high-bit repetition counts. Compare full output words, counter returns, all global
state, all queue leaves, unrelated queue bytes and guards with the separate
native oracle. This extends a private construction/consumer test; it does
not construct a scheduler-owned run queue or prove shared-object authority.
No new L1 operation or broad rollout is proposed.

All six original bodies pass fresh canonical stock admission in one caller
context (21,572 analyzed instructions, seven loaded BTF/JIT functions).
Separate four-vCPU native/BPF guests match 1,024 paired cases, zero
differences. The tests cover every defined shift count, both folding branch
outcomes, and zero through 32 original power-loop iterations. The array's
complete 24 bytes and its guards are observed alongside the queue/global
state. `calc_load_fold_active`, `get_avenrun` and `calc_load_n` add three
distinct source proofs; the other bodies are repeated controls. None of the
three new bodies occurs in the historical BusyBox trace; all have matching
configured-image function symbols. This is not a general constructor,
arbitrary entry-context or whole scheduler proof.
[Result and reproduction](../archive/experiments/u-imports/LOAD-EXPORT-CLOSURES.md).

### Private pointer clearing

Clearing a field is a write of NULL, not a release of the object previously
named by the field. The supported caller either constructs unpublished private
storage or clears a non-owning borrow while its separately held pointee stays
live. The stock verifier follows the actual stack allocation and any borrowed
stack pointer into the static callee; no kfunc, native entry or cast changes
its permissions. An object carrying a verifier-owned reference must still
have that reference released or transferred by a separately proven protocol.
The write report neither consumes that obligation nor proves it absent.

All-zero pointer representation is the matching Linux x86/default-address-space
and BPF contract, with eight-byte pointers in the source IR and BTF. Non-integral
address spaces receive no pointer-clear contract. A memset or integer zero
span must enumerate complete pointer and scalar leaves with no padding. Source
volatility, alignment, ordering and the store/intrinsic are preserved. This
rule describes writes and relies on ordinary stock caller-context checking;
it does not implement shared-field authority, lock pairing, publication or
destruction. Full allocation/lifetime/reference handling is still required
before applying it to an owning or shared object.

### Private pointer argument retention

A source constructor may store a caller's pointer argument into one complete
BTF pointer field with the same stripped BTF pointee type. The C++ analysis
records its argument index in `pointer_argument` (and the field metadata),
retaining the exact original pointer store. It neither inserts a cast nor
changes a verifier pointer kind. Nondefault-address-space arguments, mismatched
pointee types, integer-derived pointers, offset/merged pointers, pointer
memcpy, partial writes and atomics receive no such contract. Integer/byte
buffers and untyped local ranges cannot be used to publish pointers under
this field contract. BTF names and tags alone supply no object authority.

The compiled fixture caller keeps the pointee allocation live and passes an
actual private, non-owning borrow or NULL. The descriptor is private stack
storage whose bounded cells the stock verifier tracks through every static
callee; reading its pointer cell preserves the originating pointer's kind,
extent and lifetime. Read-only metadata in the descriptor is interpreted by
the compiled source exports. It does not change the verifier's own access
permission on the allocation.

The caller retains responsibility for any reference it owns. Storing an
alias does not consume a verifier reference; clearing the alias is not a put.
Escaping into shared structures needs the separate ownership/publication/
synchronization protocol in the allocation and reference designs. The new
column is a source identity record, not a proof of borrowing or a reference
transfer operation. Only the linked caller context supplies those facts.

### Buffer footprints and closure placement

The source descriptor clone also has an opaque public storage view:
`struct bpf_dynptr` declares two integer words, while the source implementation
uses the private descriptor layout. Its original 16-byte memcpy/memset is
retained. The footprint report describes the exact public `__opaque[0..1]`
words; their integer declaration does not establish scalar contents, pointer
authority or a resource transfer. A complete copy between private stack
objects preserves the actual spill/reload pointer kind under stock
caller-context verification. Reading through the copied pointer after
clearing the source alias checks this tracked borrow while its payload stays
live. Opaque words must never serve as justification for casting unknown
integer bits into a pointer. Copies involving explicitly typed pointer leaves
still require a separate contract; the pass is not relaxed for this pilot.
Owning references, escaping destinations and shared publication remain open.

Array elements retain their BTF member and index. For integer-buffer arguments
(including bytes and wider integer elements),
LLVM ScalarEvolution supplies a finite affine source footprint (start, stride,
count and store width); unknown recurrence counts and wrapping extents are
refused. A strided footprint does not grant every byte between its endpoints.
Conditional execution can reduce the set of actual writes. These are source
analysis facts, not additional permission for the caller's pointer.
Reports express these footprints in bytes regardless of the source element
width. A fixed memcpy/memset to such a buffer retains its original extent and
alignment; no record identity or enclosing allocation is inferred. The
caller must establish the complete destination extent and source lifetime.
Void, pointer-element and record buffers receive no integer-buffer contract.

Fixed-size local memcpy/memset operations must fit their actual LLVM alloca.
They remain intrinsics until ordinary backend lowering. Empty assembly keeps
its LLVM operands and memory clobbers; nonempty unlifted instructions and
other effectful intrinsics remain explicit failures; original LLVM assumptions
are retained without granting write authority. The source scrub and
compiler barrier in the buffer pilot are retained.

The existing component subprogram pass makes LLVM linkage and emitted BTF
linkage agree, so caller-context verification actually occurs. Its private
placement preserves the source prototype and body; the pilot does not use
IPO argument specialization into globals. Complete closure auditing rejects
external implementations, unresolved indirect calls and unlifted assembly.
Anonymous source records use the typedef from the exact BTF prototype;
the fixture header does not guess an unrelated record layout. The oracle-only
ABI preparation retains the original assembly and emits no write contracts.

The compiled owner supplies construction and lifetime. The compiled runtime
must bind type-compatible exports and enforce exactly each source function's
field set for shared objects, while the upstream checker retains pointer kind,
offsets, size, type, bounds and lifetime checks. A supported stock interface
for arbitrary shared Linux layouts and per-function write authority is still
an obligation; the private-storage pilots do not implement it. Grouping
functions into a component grants no extra writes.

Type changes migrate every live object and switch every function touching its
layout in one epoch. Source locks, RCU and atomic ordering remain separate
contracts. Permission neither acquires a lock nor creates an owned reference.
Per-CPU writes additionally require real instance selection and CPU stability.

## Soundness of the supported subset

1. The input is the original configured Linux IR, including all callees.
2. Source-layout fixtures have checked sizes and accessed-field offsets;
   allocation alignment also satisfies the original access alignment.
3. The caller constructs private, live writable objects. Static subprogram
   checking follows the same bounded pointers into every source load/store.
4. No source computation, branch or write is substituted. Ordinary BPF
   codegen implements the scalar operations; the volatile accounting access
   is retained. Every access remains checked by the stock verifier.
5. Differential execution compares returns, every initialized/result field,
   and unchanged bytes outside those fields against the separate native arm.

This establishes the tested private-storage closures. It proves neither
concurrent synchronization nor arbitrary allocation, ownership transfer,
shared pointer publication, bitfield read-modify-write, migration or replacement.
It is not a proof for every possible source calling context.

### RTC constructor and read-only consumers

The next closure pilot links the original `rtc_time64_to_tm`,
`rtc_tm_to_time64` and `rtc_valid_tm` source bodies. The compiled owner
constructs an unpublished, exact-layout `rtc_time` through the first export;
the other exports consume that same allocation. Conversion writes its nine
integer fields directly. The current C++ component linker follows the IR
operands to retain the original month-length table and its initializer,
rather than importing native data or recreating it in a fixture. LTO-inlined
calendar arithmetic remains part of the original bodies.

Static caller-context verification must prove all stores, subsequent reads
and the source validator's table index against the actual allocations. The
fixture compares round trips, valid/invalid returns, the entire output object,
its surrounding guards and padding with the separately executed native arm.
Its bounded date inputs and deliberate invalid field values are test inputs,
not runtime guards inserted into source code. This is a private output and
consumer protocol; it grants no shared RTC authority, hardware access,
clock state, locking or general object lifetime proof.

All three bodies are stock admitted and running: separate four-vCPU guests
match 1,024 paired cases, including all twelve months, the epoch boundary,
2000's leap day, the non-leap centuries 1900/2100 and year 9999. Fresh canonical
stock admission analyzes 2,949 instructions with the unchanged 1,000,000
limit; the actual loaded BTF retains all three bodies and the driver.
The first attempt retained unrelated whole-kernel file assembly and stopped
before codegen. The C++ data report plus ordinary LLVM extraction retains
selected bodies and initializers; source inline assembly and unresolved calls
remain visible. The three selected RTC bodies contain neither.
[Result and reproduction](../archive/experiments/u-imports/RTC-WRITE-CLOSURES.md).

For the buffer subset, caller-context verification must also establish the
full allocation extent and the round/loop bounds. The footprint report does
not bound a source parameter at runtime: the fixture supplies source-valid
round counts and the stock verifier propagates them through compiled calls.
Arbitrary loop inputs and shared/escaping buffers remain unproven.

## Caller-owned aggregate return storage

Clang lowers a C structure return to a hidden `sret` pointer supplied by its
compiled caller. That pointer is real caller-owned storage, not a native
argument helper. The C++ write pass maps it to the source BTF return record,
requiring the LLVM allocation size, element types, member offsets and widths
to agree. Original stores and zeroing remain; their write records identify
the actual LLVM result argument. The compiler uses the same explicit
pointer/void ABI in callers and callees, removes the target-specific `sret`
marker and describes that physical signature in defined-function BTF. Source
formal debug arguments move one position; source body/debug locations stay.
The private caller's actual bounds and lifetime supply stock-verifier facts.

Some matching-image encoders omit aggregate-return FUNC records. For that
observed case, the source debug return record can select a unique complete
BTF record only if its name, size, direct integer members, signedness, offsets
and widths agree with both source debug information and LLVM storage.
This fallback grants no contract to other pointer arguments and refuses
ambiguous, differently signed, nested, pointer or incomplete records.
Coerced aggregate returns and general by-value argument lowering remain
outside this rule. No allocator, native binding, pointer cast or ownership
transfer is supplied by it. L1 needs no new operation for private storage.

Pilot: the original `rtc_ktime_to_tm` wrapper and its entire
`rtc_time64_to_tm` closure, retaining source nanosecond ceiling and complete
result zeroing. This pair has no external data dependency. The compiled owner supplies the
result storage and separately calls the calendar export on an independently
computed ceiling to check all nine fields. Both bodies pass fresh canonical
stock admission (6,018 analyzed instructions, three JIT subprograms).
Separate four-vCPU native/BPF guests match all 1,024 paired cases, including
negative sub-seconds, signed timestamp extremes, every calendar byte, padding
and guards. The callee was already counted; the wrapper adds one distinct
source body. The missing-FUNC fallback describes only its private result
storage; it grants no contract to other arguments. Seventy-four host contract
controls pass. [Result and reproduction](../archive/experiments/u-imports/RTC-RETURN-CLOSURES.md).

## Private VMA protection update: pilot design

Link the intact `vma_set_page_prot` closure with its original
`vma_wants_writenotify` and `vma_fs_can_writeback` bodies. Preserve its
eight-byte volatile `vm_page_prot.pgprot` store, preceding local volatile
read and source branch that drops sharing from the selected protection.
The existing C++ component linker retains the original protection table,
supported-PTE mask and no-op backing-device initializer. These are source
data definitions, not live native objects or reconstructed policy tables.

The compiled fixture owns an aligned, unpublished VMA and ops record. Its
file is NULL; callback fields contain actual compiled fixture exports whose
presence the source predicates inspect. The fixture invokes that export
separately. Test all low permission/shared combinations, neighboring storage
flags, callback-presence profiles and initial protection values. Compare
the complete VMA and ops post-state, normalizing pointer identities only
after checking their equality, and check guards and every unrelated byte.
Run the native source separately; it supplies the protection oracle.

Stock caller-context verification supplies pointer bounds and lifetime;
the write report describes the original field without granting new
authority. L1 needs no new primitive. Successful complete-closure admission
and paired four-vCPU execution are still required before counting the writer.
This fixture proves neither shared mmap locking, callback invocation through
Linux ops, writeback through a real file/mapping, CPU-dependent mask updates
nor page-table hardware effects. Those remain complete-closure obligations.

Result: all three bodies pass fresh canonical stock admission, and separate
four-vCPU native/BPF guests match 1,024 cases with zero differences. The actual
program retains all source bodies, driver and fixture callback (five JIT
subprograms, 2,271 bytes); stock admission analyzes 10,352 instructions.
The two helpers repeat V's earlier proofs; only the writer adds new credit.
The production pass now invokes the existing MC private bit-update lowering,
whose memory-order/escape exclusions are retained. Seventy-six write-contract
controls and the production lifter's 24,192 host comparisons/seven unsupported
controls pass. [Result and reproduction](../archive/experiments/u-imports/VMA-PROTECTION-CLOSURES.md).

## Closure pilots — 2026-10-07

| Source function / complete closure | Scalar writes | Admitted | Running |
| --- | --- | ---: | ---: |
| `bprm_stack_limits` / singleton | `linux_binprm.argmin` | 1 | 1 |
| `vm_stat_account` / singleton | `mm_struct.total_vm`, `exec_vm`, `stack_vm`, `data_vm` | 1 | 1 |
| `chacha_permute` / singleton | All 16 `chacha_state.x` elements | 1 | 1 |
| `chacha_block_generic` → `chacha_permute` | State counter, 64-byte output; private copy/scrub | 1 | 1 |
| `hchacha_block_generic` → `chacha_permute` | Two 16-byte copies to `u32 *` output; private copy/scrub | 1 | 1 |
| `minmax_running_max` → `minmax_subwin_update` | Complete `minmax.s[0..2]` sample fields | 1 | 1 |
| `minmax_running_min` → `minmax_subwin_update` | Complete `minmax.s[0..2]` sample fields | 1 | 1 |
| `minmax_subwin_update` / singleton | Complete `minmax.s[0..2]` sample fields | 1 | 1 |
| `pidfs_prepare_pid` / singleton | `pid.ino`, complete NULL writes to `stashed` and `attr` | 1 | 1 |
| `bpf_dynptr_set_null` / singleton | Complete zero descriptor: `data`, `size`, `offset` | 1 | 1 |
| `bpf_dynptr_init` / singleton | Complete pointer argument store to `data`; `size`, `offset` | 1 | 1 |
| `bpf_dynptr_set_rdonly` / singleton | Source read-modify-write of `size` flag | 1 | 1 |
| `__bpf_dynptr_is_rdonly` / singleton | Read-only member of the constructed descriptor protocol | 1 | 1 |
| `bpf_dynptr_clone` / singleton | Original complete opaque descriptor copy or rejected-NULL clearing | 1 | 1 |
| `bpf_dynptr_is_null` / singleton | Source public-view pointer-state query | 1 | 1 |
| `bpf_dynptr_is_rdonly` / singleton | Source public-view flag query, including NULL behavior | 1 | 1 |
| `inode_set_bytes` / singleton | Original block/remainder stores | 1 | 1 |
| `__inode_add_bytes` / singleton | Original carry and block/remainder updates | 1 | 1 |
| `__inode_sub_bytes` / singleton | Original borrow and block/remainder updates | 1 | 1 |
| `nonseekable_open` / singleton | Original `file.f_mode` clear of seek/pread/pwrite bits | 1 | 1 |
| `stream_open` / singleton | Original `file.f_mode` stream/atomic-position update | 1 | 1 |
| `shmem_file_open` / singleton | Original `file.f_mode` direct-I/O bit, including error path | 1 | 1 |
| `set_normalized_timespec64` / singleton | Original normalized seconds/nanoseconds stores | 1 | 1 |
| `time64_to_tm` / singleton | Original calendar output stores | 1 | 1 |
| `rtc_time64_to_tm` / singleton | All nine original `rtc_time` stores | 1 | 1 |
| `rtc_tm_to_time64` / singleton | Read-only consumer of the constructed RTC object | 1 | 1 |
| `rtc_valid_tm` / singleton | Read-only validator, including original month-length table | 1 | 1 |
| `rtc_ktime_to_tm` → `rtc_time64_to_tm` | Original aggregate-result zeroing and compiled callee stores | 1 | 1 |
| `vma_set_page_prot` → `vma_wants_writenotify` → `vma_fs_can_writeback` | Original volatile `vm_page_prot.pgprot` store; helpers repeat V's proofs | 1 | 1 |

The first two are real BusyBox-traced cohort functions. One eBPF fixture entry links
both complete source bodies as static members: three JIT subprograms, two
compiled calls, zero external source implementations. Two separate four-vCPU
KVM guests execute the BPF arm and native oracle. **1,024 cases, zero output
or unrelated-byte differences.** Cases include negative/pathological argument
counts, stack-size caps and insufficient space, each accounting classification,
positive/negative page deltas and unsigned wraparound. No live Linux object
is imported or taken over.

The first placement attempt rejected `vm_stat_account` as `mem_or_null`:
LLVM internalization left its debug linkage global. Applying the retained
subprogram finalizer fixes the emitted linkage; the pointer checks remain.
Seven host diagnostics cover the scalar contract and six refusals.

The buffer pilot is a second compiled fixture entry with both original source
bodies and their direct call: three JIT subprograms, zero external source
implementations. Separate four-vCPU native/BPF KVM guests compare all 16 state
words, all 64 output bytes and surrounding guards on **1,024 cases with zero
differences**. Tested rounds are 8, 12 and 20; cases include zero state words
and counter wraparound. A repeat of the first two pilots still matches all
1,024 cases. Sixteen host cases cover scalar/array/range acceptance and
unsupported writes, including gapped strides, unknown extents and stack overflow.

Source: canonical `20261006-2d3e88d9f`, Linux 7.1.8/LLVM 18.1.3. Test bed:
post-removal kernel `29b9b93fd`, with `CONFIG_NET=y` for syscall test-run;
source layouts come from the canonical image, not the test-bed ABI.
Raw: `results/u-field-closures-20261007/` (initial rejection), `final/`
(successful final-artifact run). Images and IR stay in `.build/`.
[Reproducer and limits](../archive/experiments/u-imports/WRITE-CLOSURES.md).
[Buffer closure evidence](../archive/experiments/u-imports/BUFFER-CLOSURES.md)
is in `results/u-buffer-closures-20261007/`.
All-eBPF boot, broad rollout and shared-object authority remain untested.

The integer-buffer extension admits the original `hchacha_block_generic`
closure without changing its two output copies, local 64-byte state copy,
scrub or compiler barrier. Its compiled caller supplies a writable, aligned
32-byte output extent and live input state; the full closure is checked in
that context. Separate four-vCPU native/BPF KVM guests compare **1,024 cases
with zero differences** in all input/state words, output bytes and guards.
The unchanged bytes beyond the 32-byte output are compared too. Rounds are
8, 12 and 20; no arbitrary-round or shared-storage proof is claimed.

The exact object additionally passes fresh stock admission in canonical
`2d3e88d9f` four-vCPU KVM, with both source bodies in the checked program.
Paired execution uses post-removal test bed `e5604910b`. The previous
ChaCha buffer pilot still matches all 1,024 cases. Thirty-one host contract
cases pass, including wider integer elements, gapped strides, fixed copies,
unknown extents and void-buffer refusal. This is one additional scoped source
function, not general shared-field authority or a rollout.
[HChaCha evidence and reproducer](../archive/experiments/u-imports/HCHACHA-CLOSURES.md).

The min/max pilot links three intact source bodies and the compiled fixture
entry, with no external implementation. Ordinary LLVM integer stores that
cover two adjacent `u32` sample fields remain unchanged; the C++ report now
records both complete leaves. Separate four-vCPU native/BPF guests match all
returns and six-word state after each of eight updates in **1,024 cases,
zero differences**. The exact object also passes a fresh stock load in the
canonical image: 3,868 verifier instructions, four JIT subprograms.
Execution uses the separate `e5604910b` test bed. All 41 host contract cases
pass; the original two scalar writers still match their 1,024 cases. Partial
leaves, padding, pointers, unions, bitfields and multi-field atomics remain
refused. This adds three scoped source bodies, not shared-object authority.
[Min/max evidence and reproducer](../archive/experiments/u-imports/MINMAX-CLOSURES.md).

The pointer-clear pilot links both intact source bodies with private stack
construction/borrow fixtures. Separate four-vCPU native/BPF guests match all
cleared fields, guards, unrelated pid bytes and the live borrowed pointee on
**1,024 cases, zero differences**. The exact object passes a fresh canonical
stock load, with all three source/driver BTF function records retained:
5,977 analyzed instructions and three JIT subprograms. Execution uses the
separate `e5604910b` test bed. All 53 host contract controls pass. This adds
two scoped source bodies; owned-reference release, publication and general
shared-field authority remain open.
[Pointer-clear evidence and reproducer](../archive/experiments/u-imports/NULL-WRITE-CLOSURES.md).

The descriptor lifecycle pilot constructs private state through the compiled
`bpf_dynptr_init` export, sets and reads its read-only flag through two compiled
exports, and clears it through the previously admitted `bpf_dynptr_set_null`.
All four source bodies remain in the same verified program. The original
constructor pointer store survives; stock caller-context verification tracks
its private borrowed payload through the stack field and checks a payload
read after the source calls. NULL construction paths are tested too.
Separate four-vCPU native/BPF guests match **1,024 cases, zero differences**.
The exact object also passes fresh canonical admission: 332 analyzed
instructions, five JIT subprograms. Sixty-two host contract controls pass,
including incompatible pointees, integer/offset-derived pointers and raw
byte/local publication refusals. No owned reference or shared slot is granted.
[Lifecycle evidence and reproducer](../archive/experiments/u-imports/BORROW-WRITE-CLOSURES.md).

The clone pilot links six original source bodies, including constructor,
read-only setter and clearing controls. Separate four-vCPU native/BPF guests
match 1,024 cases with zero differences; the exact object passes fresh
canonical stock admission (573 analyzed instructions, seven JIT subprograms).
The copied pointer remains usable after the source alias is cleared, without
freeing or changing its private payload. NULL cloning returns the original
error and clears a previously constructed destination. This adds three
scoped bodies using the existing compiler, not a general pointer-copy or
ownership lowering.
[Clone evidence and reproducer](../archive/experiments/u-imports/CLONE-WRITE-CLOSURES.md).

## Private time outputs: pilot design

`set_normalized_timespec64` and `time64_to_tm` have singleton source closures.
Their compiler form keeps the complete original bodies and signatures as
static subprograms checked in their compiled caller's context. The existing
LLVM MC lifter interprets their inline assembly; the write-contract analysis
records complete `timespec64` and `tm` fields using the source BTF prototypes.
No field accessor, native caller or replacement algorithm supplies a write.

The compiled fixture owns unpublished exact-layout outputs. Its integer input
construction bounds normalization work while including negative seconds,
negative/subsecond/overflowing nanoseconds, and timezone adjustments across
day boundaries. Actual allocation bounds and scalar ranges reach the stock
verifier through the static calls. There is no per-call object copy-in or
writeback: copying the final fixture output to the answer is measurement only.
Native Linux source runs separately as the differential oracle, including
the original assembly and normalization loops. Compare all output bytes,
padding, unselected-object bytes and guards; do not infer an arbitrary-input
termination proof, shared-field authority or realtime clock synchronization.

L1 provides no additional primitive for this pilot. The compiler uses the
existing idiom form, not a per-function lowering or a change to verifier rules.
Successful admission and execution must be measured before either body counts.

Result: both original source bodies pass fresh canonical stock admission
and separate four-vCPU native/eBPF guests match all 1,024 cases, zero
differences. The exact program has both source bodies and the driver in
loaded BTF (three JIT subprograms, 2,024 bytes); canonical admission analyzes
1,809 instructions with the unchanged verifier limit. Native normalization
and calendar-range controls pass, all output/padding bytes match, and guards
and the unselected object remain unchanged. This adds two scoped bodies, not
general clock state or arbitrary-input loop coverage.
[Evidence and reproducer](../archive/experiments/u-imports/TIME-WRITE-CLOSURES.md).

## Argument-dependent integer buffers

Pilot design: original `__bitmap_and`, `__bitmap_or` and `__bitmap_xor`,
each with a complete leaf closure. Their writes depend on the source `bits`
argument, so a declaration with a constant offset/trip count cannot describe
them. Keep their original loops, masks, source loads, destination stores and
return values. No artificial source loop cap or substituted bitmap algorithm
is emitted.

The C++ analysis may record a **symbolic integer-buffer write** when its
destination derives directly from an exact source-BTF integer-pointer
argument. The actual instruction remains the expression for its address;
the annotation identifies the source argument, integer element width and
write width. Unknown extents are explicitly symbolic, never zero-length or
an invented bound. Constant negative offsets, erased/integer-made pointers,
pointer-valued stores, record/union fields and dynamic memory-copy lengths
remain outside this subset. Fixed footprints retain their existing format.

L1 supplies no additional service. An unpublished compiled fixture owns the
complete buffers and constructs bounded inputs; stock verification of static
source callees must track those allocations and scalar ranges through every
loop and tail access. The annotation grants no allocation, writable kernel
pointer, lifetime or general field authority. Shared bitmap synchronization,
arbitrary bit counts and an independently admitted generic export remain
unproven. A failed stock load stays a failed pilot.

Use separate four-vCPU native/BPF guests to compare return values and all
destination/input/guard bytes, including zero, word-boundary, partial-last-word,
maximum-buffer and aliasing cases. Retain out-of-range rejection diagnostics;
no compiler repair can make a bad access qualify. Admission and execution
must be measured before counting these source bodies.

Result: all three original bitmap bodies compile, pass fresh canonical stock
admission and run in separate four-vCPU native/BPF guests: 1,024 paired cases,
zero differences. The loaded BTF contains the driver and all three source
functions; no inlined-only body credit is needed. Canonical admission analyzes
5,110 instructions under the unchanged budget; four JIT subprograms total
1,673 bytes. Four symbolic eight-byte source write sites remain, with no
external source dependency. The 4,096-bit negative fixture fails stock load
at the actual allocation boundary (`value_size=144 off=144 size=8`); no unsafe
native case is executed. The private fixture covers all bit counts 0–256,
both call orders and four alias modes, comparing the full 144-byte state and
intermediate destination words. These are caller-context proofs, not an
arbitrary-size, shared-ownership or synchronization result.
[Evidence and reproducer](../archive/experiments/u-imports/BITMAP-WRITE-CLOSURES.md).

### Bitmap range writes: pilot design

Next test the complete original leaf closures `__bitmap_set` and
`__bitmap_clear`. Their starting pointer, advancing loop pointer and last-word
mask depend on both `start` and `len`. Use the same symbolic integer-buffer
declaration; retain the actual address expressions, read/modify/write stores,
signed loop condition, masks and zero-length path. No new L1 primitive or
per-function compiler rule supplies their behavior.

For a loop/exit PHI, the C++ analysis follows pointer GEPs, PHIs, selects and
pointer bitcasts. Every terminal must be the same source pointer argument;
loads, calls, integer-made pointers, other arguments and mixed allocations
are refused. A visited set terminates cyclic graph inspection; a cycle alone
cannot supply an argument root. This establishes source attribution only,
not a bound: preserve the original SSA address and let the stock verifier
check the actual access in the caller context.

The compiled caller owns two unpublished four-word buffers with guards. It
constructs `start` in 0–127 and a nonnegative length in 0–63 or 129, so every
range ends at or before bit 256. Static caller-context verification must
establish the original accesses and loop termination. Separate four-vCPU
native/BPF guests compare intermediate words, complete final buffer/guard
state and inputs, in both set/clear orders. Include zero length, word crossings,
partial masks, exact final boundary and repeated-operation idempotence.

The declaration grants no bounds or authority. These tests do not establish
arbitrary signed lengths, shared bitmap synchronization, C subobject isolation
within map storage or an independently admitted arbitrary-buffer export.
Count either source body only after actual stock admission and execution.

Result: both original bodies compile, pass fresh canonical stock admission
and run in separate four-vCPU native/BPF guests: 1,024 paired cases, zero
differences. All source instruction bodies remain unchanged apart from write
annotations and the existing ABI placement; both original loop annotations
remain. Four symbolic eight-byte stores survive, and loaded BTF contains both
source functions and the driver (three JIT subprograms, 1,483 bytes).
Canonical admission analyzes 1,153 instructions with the unchanged budget.
Observed inputs include 128 starting offsets, 65 lengths, eight zero-length
cases, 760 word crossings and four ranges ending at bit 256; repeated set or
clear is identical in every case. All 96 final buffer/guard bytes and the
intermediate words match. Five new attribution controls include advancing
PHIs and refusal of loaded, mixed and rootless cyclic pointer graphs.
[Evidence and reproducer](../archive/experiments/u-imports/BITMAP-RANGE-CLOSURES.md).

### Argument-sized clearing: pilot design

Use complete original `__bitmap_shift_left`, `__bitmap_shift_right` and
`__bitmap_complement` leaf closures. Preserve the shifts' directional word
loops and their source dynamic `memset` tail/prefix clearing. Before write
attribution, LLVM's standard `expandMemSetAsLoop` may lower a nonvolatile,
nonconstant-length memset to an explicit byte loop, including the zero-length
case. Preserve the fill value, destination and length. Constant and volatile
operations remain unchanged; they receive no new permission or unproved
ordering interpretation. Existing dynamic memcpy lowering stays unchanged.

The original memset permits these ordinary byte stores; stock verification
must establish their actual addresses and loop bounds, with no synthetic
length limit. This form leaves no native clearing implementation. The same
exact source-BTF integer-buffer attribution records the generated byte stores,
not an invented object extent. L1 supplies no new service.

A compiled caller owns three unpublished four-word buffers with guards and
uses the original complement export to initialize its destination. Test 0–255
shifts of a 256-bit buffer, both shift orders and separate/in-place sources.
Compare all final bytes, intermediate destinations and guards in separate
four-vCPU native/BPF KVM guests. Native source keeps its original memset.
Arbitrary bitmap sizes/shifts, volatile clearing, concurrent publication and
ownership/context producers remain outside this pilot. Count only after
complete stock admission and differential execution.

Result: the clearing prototype removes the backend's variable-extent intrinsic
failure and all three source bodies compile. The composed closure is **not
admitted or running**. Both the execution bed and a fresh canonical four-vCPU
stock load reject the original right-shift word loop at
`value_size=144 off=144 size=8`, before a BPF test case executes. Its pointer
induction and trip counter lose their relation in verification; disabling LLVM
loop strength reduction still rejects the integer-index form. The generated
clearing loop has not been independently admitted by this experiment.

The separate native oracle completes 1,024 valid cases; there are no paired
BPF cases and no measured differential result. Eleven host controls pass,
including 16,705 byte-transfer cases per original/lowered arm; these are
bounded host diagnostics. LLVM ScalarEvolution does not prove the examined
alternative latch equality, so no assumed equality, rewritten source bound or
larger fixture allocation is used. This remains an explicit prototype, with
no new idiom coverage or rollout. Next establish a generic, source-equivalent
form that preserves the coupled word-index bound.
[Failure evidence and reproducer](../archive/experiments/u-imports/BITMAP-SHIFT-CLOSURES.md).

### Coupled distance/index exits: pilot design

A loop can have two integer PHIs advanced by one on the same backedge: a
counter starting at zero and an absolute index starting at `zext(start)`.
The exit compares the next counter to `zext(end - start)`. A C++ LLVM pass may
compare the existing next absolute index to `zext(end)` instead, only when a
dominating unsigned condition proves `start < end`. Bounds must be invariant
integer expressions with defined or frozen leaves, the widths and PHI edges must agree,
and the next index must dominate the comparison. Signed, wrapping, unrelated
and unknown forms stay unchanged. No new runtime guard or assumed equality
is introduced, and no memory access, store, write authority or L1 service changes.

Soundness follows by induction: after iteration `k`, the two PHIs are `k`
and `start + k`. On the guarded path `N = end - start` is positive and has no
unsigned subtraction wrap; zero extension therefore retains that distance.
For every iteration through the original exit, `start + N = end`, with no
wide overflow. Consequently the equality (or inequality) exits coincide.
Potential poison in the original dominating comparison already makes that
entry undefined; undef bound leaves are refused so they cannot make separate
uses choose different values. Original arithmetic flags and other exits stay.

Apply only as an explicit pilot to the three original bitmap-shift/complement
bodies and the existing private fixture. Native oracle source stays unchanged.
The stock verifier must establish the coupled index accesses and all clearing
loops in the complete composed object; differential execution must cover the
same 1,024 valid cases before any new source admission is counted.


Result: all three original bodies compile, pass fresh canonical stock admission
and run in separate four-vCPU native/BPF guests: **1,024 paired cases, zero
differences**. The normalized exit matches only the right-shift body; both
shifts retain their generated clearing loops and five source write records.
The explicit pilot disables LLVM loop strength reduction for the whole BPF
object to preserve integer indices. That optimization setting alone previously
failed; the new exit with default pointer-strength-reduced codegen still fails.
With both, canonical admission analyzes 3,904 instructions with unchanged
limits (six states per instruction, 172 total/159 peak); loaded BTF includes
all three source functions and the driver, four JIT subprograms/1,926 bytes.

Thirteen host controls and all 65,536 eight-bit bound pairs pass, along with
257 short 32-bit spans near signed/unsigned boundaries and equal/reversed
bounds in both original/lowered arms. These bounded diagnostics support the
induction argument; they are not a universal execution proof. Current M2 host
tests: 271 pass. Completed scoped U bodies move 46→49, writes 42→45; no shared
ownership, arbitrary-buffer admission, complete subsystem or boot is claimed.
[Evidence and reproducer](../archive/experiments/u-imports/BITMAP-SHIFT-BOUNDS.md).

### Mixed-width bitmap conversions: pilot design

`bitmap_from_arr32` and `bitmap_to_arr32` exercise ordinary integer-buffer
writes across 32/64-bit representations: a loop advancing two halfwords,
conditional high-half accesses, rounded lengths and tail masking. Use the
existing exact source-BTF integer-buffer attribution; preserve every original
loop, access width and mask. No new memory permission, synthetic object extent,
native conversion service or L1 change is needed. The stock verifier must
establish every access against the compiled caller's actual allocations.

The caller owns four distinct unpublished buffers (two four-word arrays and
two eight-halfword arrays), each with guards. It constructs inputs through the
original complement and conversion exports, then tests both conversion orders
for lengths 0–256 bits. Observe intermediate outputs and all 192 final buffer
and guard bytes in separate four-vCPU native/BPF KVM guests. In-place aliases,
arbitrary extents, shared publication and ownership/context producers are
outside this pilot. Count only after complete admission and paired execution.

Prototype range normalization: after component linking, a local definition
called only directly can expose a source-proved nonnegative rounded tail
index by widening the rounded count before decrementing, instead of zero-extending
the decremented narrow index. Match `ceil(n / 2^k) - 1`, where rounding is `(n + 2^k - 1) >> k`.
Every use of the definition must be a direct call, every caller's LLVM
KnownBits maximum must exclude rounding overflow, and a dominating source
nonzero test of `n` or `n & mask` must establish `n > 0` at the extension.
The argument must be noundef; unknown/external callers and escaped definitions
are refused. No presumed caller range becomes an attribute or runtime guard.

Then `1 <= ceil(n / 2^k) <= 2^(w-k)-1`, for `0 < k < w`. Its predecessor
is nonnegative. For any constant `0 <= s < w`,
`floor((q-1)/2^s) = ceil(q/2^s)-1` when `q >= 1`. Widen `q` before
the optional second rounding and decrement; the wider integer cannot overflow
those operations. The numerical index is unchanged at this guarded site.
Preserve the original length rounding, loads, stores and masks. This
changes only a proved integer representation, supplies no write permission,
and leaves the stock verifier to establish the actual allocation bounds.
The native oracle retains the original unsigned representation. Test refused
wrapping/unguarded/escaping forms and compare original/lowered integer results
before counting a real closure admission.

Result: the widened-count form compiles, admits and runs all three bodies (the two
conversions plus repeated complement), with **1,024 paired cases and zero
differences** in separate four-vCPU KVM guests. Default LLVM codegen suffices;
there is no index-preservation flag. Fresh canonical stock admission analyzes
1,683 instructions (five states/instruction, 103 total/100 peak) with unchanged
limits; all three source FUNC records survive, four JIT subprograms/2,036 bytes.
All seven source stores, step-two loops and masks remain. Original zero-extended
indices reject after 763 analyzed instructions; an intermediate signed-index
form also rejects after 777. Neither failed control executes BPF cases.

Twenty-one host controls pass, including 256 byte inputs and 10,020 32-bit
inputs per original/lowered arm near signed/unsigned and rounding boundaries;
these are bounded diagnostics. Current M2 host suite: 279 tests pass. The two
new conversion bodies move completed scoped U 49→51 compiled/admitted/running,
private write bodies 45→47; repeated complement earns no new credit. Arbitrary
buffer extents, isolated subobject bounds inside map storage and shared
ownership/context remain unproven. The pass is an explicit closed-component
pilot, not a permission for independently callable arbitrary-buffer exports.
[Evidence and reproducer](../archive/experiments/u-imports/BITMAP-ARRAY-CLOSURES.md).

### Explicit void byte streams: pilot design

A source `void *` argument supplies no BTF object layout. Declare only original
non-atomic integer-byte stores whose destination graph consists of default
address-space byte GEPs, PHIs/selects and bitcasts ending at that one argument.
Reject untyped loaded/erased/mixed roots, record projections, larger stores and pointer
representations. Exact scalar pointers retain their existing declarations.
No typed object, allocation extent, field authority or lifetime is inferred
from the void signature; stock caller-context allocation checks remain required.
LLVM's standard expansion of a nonvolatile dynamic memcpy retains its source
length and destinations as ordinary byte stores. The native oracle retains
its original intrinsic. Byte views have the same address/value/order as the
source operations, so they add no behavioral or permission change. Source
memcpy's non-overlap precondition still applies.

Pilot the complete `memory_read_from_buffer` body with the original compiled
ChaCha pair as its input producer. A private driver owns distinct 64-byte
source/output buffers, the original state object and a typed 64-bit cursor;
observe all 264 state/guard bytes, the full intermediate destination, both
reads' returns and cursor values. Available data is a constant 0, 32 or 64
bytes in each caller branch. Exercise
zero/full/partial copies, requests clamped to available data, exhausted offsets,
negative offsets and the maximum signed offset in two selections/1,024 cases.
Compare against native source in a separate four-vCPU guest, then freshly admit
the exact object on the canonical stock image. Shared publication, arbitrary
extents and isolated C subobject bounds remain outside this pilot.

The complete three-body closure is admitted and runs on 1,024 paired cases
with zero differences. The earlier broader variable-window caller also
compiles all three bodies but is rejected at a map boundary: its remaining
length and cursor relation is not proved by the stock verifier. Narrowing the
pilot caller to constant windows does not establish that broader context.
No inferred buffer permission, added bounds guard or native effect is used.
[Evidence and reproducer](../archive/experiments/u-imports/BYTE-READ-CLOSURES.md).

### Closed aggregate register results

Small source-target record results and flattened by-value operands are not
necessarily the BPF frontend's ABI. Inside a closed component keep the
original source LLVM signatures and use ordinary `InlineFunction` on local
aggregate-return calls. Require exact direct call types, no escaped/public
interface, no variadic or musttail call and an acyclic defined direct LLVM call graph;
respect noinline. Assembly stays and needs lifting/dependency resolution.
Missing/indirect dependencies stay unresolved. This is not
a general by-value ABI converter or an adapter for native callers.

LLVM inlining substitutes the complete original body, including its stores,
control flow, saturation decisions, atomics and ordering; it creates no
result buffer, pointer authority, ownership transition or bounds guard.
Preserve debug scopes and original field/range/global write declarations on
cloned writes. Inlined bodies count only with the containing program's loaded
BTF and surviving source instruction scopes. The canonical record layout and
LLVM source ABI remain unchanged in both compilation and the separate oracle.

Pilot `timespec64_add_safe`, `ns_to_timespec64` and their original normalization
callee together. The caller constructs positive normalized operands through
`set_normalized_timespec64`, observes saturation/carry at TIME64_MAX and
exercises signed nanosecond conversion including S64_MIN. All private operands,
results and guards remain in one live caller frame and are observed. Source
loops stay; the fixture's finite value ranges are not assumed for other entries.
The earlier map-backed operands lose nanosecond bounds and hit the stock
instruction budget. Their failure remains a control; stack admission does
not prove general shared-field ranges or independently callable exports.
[Evidence and reproducer](../archive/experiments/u-imports/TIMESPEC-ARITHMETIC-CLOSURES.md).

### Borrowed buffer cells and minimum distances

A byte store reached through a loaded source pointer field needs a declaration
of that path, separately from a write to the pointer cell itself. C++ joins the
source formal to its exact BTF record, follows constant by-value offsets to
one complete pointer cell, and accepts byte GEPs from that same simple load.
The pointee must be void or a one-byte integer. Partial cells, unions, wider
elements, function pointers, erased addresses and atomic/volatile pointer
loads remain unsupported. `ebpfos.source.write.borrowed` records source
function, argument, containing type, field, cell offset and byte access width.
It grants neither an allocation extent nor lifetime, ownership or permission
to modify the pointer cell. The original loaded pointer and every access
remain subject to stock allocation/bounds checks. No L1 helper is needed.

A source constructor may store a different borrowed pointer argument into
its caller's stack descriptor. Extend ordinary constructor inlining to that
case: the callee is local, fully defined, nonrecursive and inline viable;
the actual destination is a caller alloca; its source field declaration names
the destination and borrowed arguments. LLVM infers nonrecursion through the
closed call graph. Preserve the complete constructor and its write/debug
declarations. Inlining introduces no pointer escape or ownership transition,
and the stock verifier sees the actual supplying allocation in the live
caller frame. Shared/global destinations stay outside this placement rule.

Split copies also expose `a - umin(a,b)`, sometimes optimized to unsigned
saturating subtraction. For defined unsigned operands, the result `d`
satisfies `0 <= d <= a`, without unsigned wrap. Extend the private scalar
analysis to observe those operations in its disposable fully inlined copy.
If every caller proves `a <= M`, the result is at most M; union all caller
contexts before emitting the existing constant remainder or zero-bit identity.
The original subtraction, copy lengths, branches and arithmetic flags stay.
Signed/unrelated minima, public/escaping contexts, recursive closures,
explicit undef/poison producers and maxima requiring a wrapping remainder
divisor yield no declaration. Traverse pure intrinsic operands when checking
explicit undefined values. This does not make an uninitialized buffer valid.
The attempted variable-divisor identity did not expose a stock range and is
discarded; its failed load is retained with the other controls.

The pilot links original `__kfifo_init`, `__kfifo_in`, `__kfifo_out` and
`__kfifo_out_peek`. The constructor binds caller-owned private backing storage;
the consumers fill, partially drain, refill across the ring boundary, peek
without advancing, and drain. Its 64-byte backing allocation has a logical
capacity of 8 or 16 one-byte elements. The 16-byte backing experiment remains
a rejected control; the broader allocation does not prove those tighter
bounds. All bytes, source indices, returned lengths and guards are compared
with the separate native oracle. V's existing private scalar range rule
carries statically proved constructor facts through source reloads. General
allocation/free, shared publication, concurrent ring access and arbitrary
element sizes remain open. [Results](../archive/experiments/u-imports/KFIFO-SOURCE-CLOSURES.md).

### Retaining a constructor's finite scalar correlation

A constructor can establish a small capacity domain through a selector and
bit-scan result, while independent scalar intervals admit impossible selector/
shift combinations. The private scalar analysis now transfers an exhaustive
finite domain in its disposable, fully inlined analysis copy. For each integer
expression, collect scalar leaves and their source-dominated LLVM ranges and
known bits. Evaluate every assignment in their Cartesian product with LLVM
constant folding, retaining repeated SSA values and select conditions. Each
source execution is included in that product; impossible assignments only
weaken the resulting zero-bit/maximum fact. Union the facts of every caller.

The analysis declines unsupported expressions, undefined folds, leaves with
more than 64 interval values, expressions larger than 64 nodes and products
larger than 4,096 assignments. These are compiler effort limits; no subset is
sampled and no verifier budget changes. Pure integer arithmetic/comparisons/
selects/casts are evaluated; PHIs and other scalar producers retain their
existing LLVM ranges as independent leaves. Unannotated integer argument
leaves are refused. The emitted constant mask/remainder is an identity over
the established domain; source capacity, addresses, copies and ordering stay.

Inspect executable undef/poison operands before cloning: ordinary inlining
can simplify them before a promoted load observer sees the original value.
Conservatively exclude the connected defined call context containing such an
origin. Debug-only undefined locations carry no executable state. The existing
post-promotion checks still exclude uninitialized observations. A constructor
fact supplies no pointer extent, object lifetime or shared write authority.
L1 needs no new operation for this private subset.

The original FIFO constructor's mask is now proved at most 15 across both
caller modes. The same complete four-body closure passes in a 32-byte backing
allocation: previous analysis 4 compiled/0 admitted/0 running, finite transfer
4/4/4, with 1,024 identical paired four-vCPU KVM cases and fresh canonical
admission. The 16-byte backing still fails: the stock checker loses a split
copy's offset/length relation. Distinct U bodies remain 65/65/65; no new general
ownership, shared/concurrent FIFO or arbitrary-extent proof is inferred.
[Result and failed controls](../archive/experiments/u-imports/KFIFO-BOUNDS-CLOSURES.md).

### Record headers, truncated consumption and skip

The same verifier-native form also admits the original record FIFO closure:
`__kfifo_init`, `__kfifo_in_r`, `__kfifo_out_r`, `__kfifo_out_peek_r`,
`__kfifo_len_r`, `__kfifo_skip_r` and the shared `kfifo_out_copy_r`.
No additional compiler rule or L1 operation is required. Keep the one- or
two-byte source header stores/loads, split payload copies, cursor updates
and memory barriers. The original constructor binds the caller's private
backing allocation; the original producer creates every observed record.
The helper's original length-output pointer refers to its consumer's actual
stack allocation. Ordinary BPF calls keep that pointer and its extent.

Reading fewer payload bytes still consumes the entire record, including its
header. Peek leaves the cursor unchanged; skip consumes the entire record
without copying. Returning zero can mean an accepted empty payload, rejected
insertion or empty read, so cursor/header observations distinguish these cases.
Only the caller checks whether a record exists before the source length and
skip exports; their original bodies are unchanged. This is a valid caller
protocol, not a compiler-inserted runtime admission check.

All seven complete bodies are stock admitted and run with 1,024 identical
paired four-vCPU KVM cases; six are new distinct bodies. Both header widths,
8/16-byte logical capacities and the full 64-byte physical backing are
observed. Header/payload wrapping, truncated read/peek, rejected insertion,
zero-length records, empty reads and skip are exercised. This proves a private
nonaliasing borrowed-buffer protocol only. It creates no heap ownership,
publication, lock, lifetime reference or shared/concurrent ring guarantee.
Arbitrary extents/element sizes and independently verified public consumers
remain open. [Result](../archive/experiments/u-imports/KFIFO-RECORD-CLOSURES.md).
