# Memory model: checked typed pointer stores

Native prototypes may combine independently typed objects and sized packet
buffers. A `__sz` parameter describes only the immediately preceding buffer;
it does not suppress the other object requirements. Source-derived forwarding
keeps the buffer's memory role and checks each separate object's contract at
every caller. It grants no field-read or loaded-pointer lifetime fact.
[Scheduler class comparison and controls](../../archive/experiments/u-imports/sized-object-contracts-20261017/analysis.md).
A compiled storage-call forwarder may capture a positive constant native
byte count and give its packet an exact writable span, independently of the
object requirement. Caller checks still reject NULL, short, read-only and
typed-object buffers; the native call checks the captured count again.
[Mixed-call comparison and controls](../../archive/experiments/u-imports/mixed-storage-calls-20261017/analysis.md).

The [original-caller retention check/CSV](../../archive/experiments/u-imports/boundary-nullability-20261014/analysis.md)
computes all-caller nullability before native bodies are replaced. A compiler
fact survives subsequent extraction until late BTF emission checks each BPF
caller; it is not an LLVM optimization promise. Exact source guards may refine
pointer members returned in ordinary aggregates, including grounded pointer
PHIs. Unguarded, inserted/integer-built and poison aggregates establish no fact.
These address facts grant no field phase, pointee, bounds or modeled lifetime;
native pointer requirements remain caller obligations. Scalar buffers keep
their memory interface. The20-function scope gains one body/full load, with
four invalid callers rejected and2,048 separate-native representative matches;
actual caller lifetimes and containing WK acceptance remain open. Manual
annotations added0; total1.

Source aliases can retain a different binding name from their native
declaration while naming the same checked image function and prototype.
Object-requirement forwarding uses the existing checked-call resolver for
that comparison, preserving its ABI and inconsistent-record refusals. It
adds a caller obligation and grants no loaded-pointer or field fact.
[Two regression recoveries and controls](../../archive/experiments/u-imports/checked-alias-contracts-20261019/analysis.md).

The [private construction source check/CSV](../../archive/experiments/u-imports/private-construction-20261013.md)
distinguishes self-links from publication using an existing guarded source
return-noalias object. Earlier helper reads and writes must exclude the
self-link cells; formal nocapture cannot excuse a reload that exports the
address. This recovers seven source values on the normal allocator
constructor's successful returns, six with source NULL checks. It grants no
allocation extent, lifetime, linked phase or effective non-null read.
The first-chunk constructor, every-writer phases and allocator restart proof
remain open; both scoped originals still reject.

Option **(b)** is approved (maintainer, 2026-10-10). Work continues without an
operator wait: counterexamples correct the end-state rule, and the maintainer may
redirect it. Linux addresses/layouts stay unchanged; the generic upstreamable
verifier extension adds checks and changes no budget. [Design](../../../docs/design.md#verification).

## Rule

Kernel storage binding and storage liveness use the same assembly obligations.
Opaque assembly can name a source allocation after its last ordinary IR use
disappears. Such a retained allocation still undergoes the existing matching-
image VAR, persistent allocation, complete layout and contract checks before
becoming a reference to the real kernel object. No private initializer remains;
unsupported assembly still needs its own lowering and verifier checks. This
representation establishes no field nullability, bound, trust or lifetime.
[Complete storage comparison](../../archive/experiments/u-imports/opaque-storage-20261018/analysis.md).

A scalar linker alias may refer to the same complete real allocation through
its existing BTF VAR. The compiler requires a strong zero-sized ELF alias at
the exact base of one persistent object, matching integer width/signedness,
alignment and const storage. It preserves the source accesses and ordinary
write checks; it supplies no field invariant or pointer capability.
[Alias controls and scoped results](../../archive/experiments/u-imports/scalar-linker-aliases-20261019/analysis.md).

Kernel code loads pointers from objects and writes through them. Stock
`PTR_TO_MEM` loads return scalars; supported BTF walks retain pointee types.
Component arguments use actual BTF global contracts, trusted only where source
entry/caller invariants justify it. BTF walks preserve user/per-CPU address spaces
and global calls reject mismatched spaces, including untrusted contracts.
Global entry states retain user/per-CPU formal restrictions; an RCU-qualified
formal is refused until its independent global lifetime is modeled.
An independently checked writable global also refuses caller reference,
RCU, allocation or non-owning lifetime facts that its ordinary entry contract
would erase. Untrusted read-only arguments can borrow without granting stores;
modeled transfer across writable globals remains unresolved.
Non-null memory arguments reject both
literal NULL and nullable pointer states at each call. L1 checks the active
function's exact IR write set, including inlined writes (`func_info_idx`), not a union of globals'
permissions. Every pointer store checks width/bounds, BTF pointee/interior
address, nullability, address space and modeled reference/RCU/ownership lifetime
before any subsystem write hook. Acquired references cannot escape without
modeled transfer; expired or explicitly untrusted values reject. Other object
lifetimes follow preserved Linux locking/RCU/refcount discipline and are **not
proven in general**.

Every pointer field has one image-wide nullability fact shared by its readers
and writers. Non-null requires every writer to store a verified non-null
pointee. Initializers, partial/bulk/assembly writes and unresolved aliases must
be included; an unverified writer makes the field nullable. A replaceable alias
stays an unresolved writer even when its current local body is available;
the compiler checks the binding before following it. [Alias controls](../../archive/experiments/u-imports/writer-aliases-20261018/analysis.md).
NULL or maybe-NULL
cannot enter a published non-null field. A nullable reload stays maybe-NULL.
A dominating source check can discharge the NULL obligation; otherwise V's
existing checked-failure pass emits an explicit check at the required use.
It supplies no pointee, trust, lifetime or write authority. A literal NULL
that conflicts with a field/call contract retains the operation and verifier
refusal, rather than becoming an always-trapping replacement. No mask or
substitute representation is introduced. Exact type/field authority alone
never establishes a valid destination.

[Scheduler store and atomic checks](../../archive/experiments/sch-file-link/nonnull-fields-20261016/analysis.md)
extend that pass to values stored into the matching image's existing non-null
pointer fields and to the actual memory operands of decoded atomic/locked
instructions. Field selection reconciles the real constant address, typed
root and complete pointer slot; unions, partial/unknown cells and stale access
descriptions establish no obligation. Existing image non-null tags and stock
read-side schemas remain checked writer requirements, never inferred read
facts. Fault-recovering memory operations retain their source failure paths.

Fresh, exclusively owned, unpublished objects may contain NULL during
construction; publication requires every non-null field initialized and
modeled lifetime intact. Source nonzero/poison addresses are never pointee
proofs. PX2's [phase control](../../experiments/proto/archive/typed-memory/list-tree-writer-phases/README.md)
observes NULL sort links/hlist terminators/tree children and poisoned deleted
links. Stronger linked/mutation-phase facts require checked obligations, not
blanket list annotations. Switches preserve those facts or quiesce, migrate
and reverify all affected users.

Field invariants follow the [generated hint rules](hints.md): whole-image
writer inference, existing Linux annotations/conditions, then proposals. They
add obligations checked at every store, never unchecked read assumptions or
per-function exceptions. [SSA origin accounting](../../archive/experiments/u-imports/pointer-origins-20261010.md)
excludes integer addresses and unproved loads/calls. Effective facts stay
nullable. [Store-site source checks](../../archive/experiments/u-imports/guarded-writer-facts-20261012.md)
use dominating NULL comparisons, including address-zero-permitted Linux IR,
only as nonzero-address evidence; they grant no pointee, lifetime or field
read contract. **Annotations added: 1**, in
[legacy image-contract proposal](../../../kernel/tools/bpf/resolve_btfids/field-obligations.tsv):
`__percpu_layout.current_task: nonnull`. It protects an existing stock helper
promise, is checked at every typed store/KOperation proof, and requires a
matching static initializer in compiler bindings. No read promotion or general
phase proof is added; qualified pointees are refused to preserve RCU/address-space tags.

[The shared source proof/CSV](../../archive/experiments/u-imports/field-source-nonnull-20261012.md)
now governs both stored values and arguments. It follows actual earlier NULL
branches and their Boolean conditions, including independently checked
selected values. Optimization-only LLVM non-null attributes and assumptions
do not establish a writer or caller obligation. The complete source reports
1,178 argument candidates; every effective field fact remains nullable.
The positive private-storage fixture matches 2,048 separate-native KVM records.
Zone CPU allocation and ring construction/publication remain unresolved;
original gains 0, annotations added 0 / total 1. Containing WK1c60a5f0ffb5
checks13 real units on9534c876d19e with fixed-hub delta0/0/0 and no diagnostic
changes; zone/ring nullable rejections remain, without isolated attribution.

The [memory inlining repair/CSV](../../archive/experiments/u-imports/memory-contract-inlining-20261017/analysis.md)
checks every explicit callee contract before exposing its body. Source NULL
proofs can discharge non-null memory requirements; otherwise the existing
matching-image terminal check is required, or the call remains. Inferred
object roles and LLVM assumptions cannot prove a contract that later inlining
might erase. The34-root comparison advances5, gains0 and loses0; all8 own
admissions remain. Seventeen fallback checks have unmeasured cost; terminal
program test-run refusal prevents an execution claim for that variant.

## Current decisive control

The 2026-10-10 strict matrix: four-vCPU KVM, LLVM 18.1.3, pahole 1.31, unchanged limits:
**12 admit / 38 reject**, two prerequisites unmeasured. Actual program BTF and
independent global contracts are checked. Negative programs are never executed.
[Every verdict/message and identities](../../archive/experiments/u-imports/typed-store-landing-20261010.md),
[52-row CSV](../../archive/experiments/u-imports/typed-store-landing-20261010.csv).

| Case | Result; verifier message/instructions |
| --- | --- |
| NULL publication/reload/unchecked destination | Reject, 8: `R3 invalid mem access 'ptr_or_null_'` |
| Same expression with explicit source NULL condition | Admit, 13; load only |
| Loaded-pointer write unchecked / source checked | Reject, 5 / admit, 10 |
| Complete source-checked insertion | Admit, 13; 64/64 full topology/effects match separate native Linux |
| Canonical two-level read (`device_is_bound`) | Trusted/untrusted admit, 16; 64/64 native read results match |
| Scalar 7 / immediate or atomic 7 | Reject: `stored value is not a BTF pointer` / `immediate is not a nullable null pointer` |
| Incompatible pointee / address space / partial store | Reject: `incompatible BTF pointee` / `incompatible address space` / `cannot access ptr member prev ... size 4` |
| Missing field / authority only for another global | Reject, 5: `field authority missing for func#1` |
| Expired RCU / expired reference / acquired-reference escape | Reject, 7/10/8: untrusted or expired / not a BTF pointer / ownership transfer required |
| Live RCU pointer into ordinary field, directly / after an ordinary parent walk | Reject, 7/9: `RCU lifetime would escape through ordinary field` |
| NULL into stock-never-NULL task fields | Reject: `NULL violates read-side nonnull field`; cgroups field absent, unmeasured |
| Literal NULL into non-null global memory argument, correct BTF | Stock incorrectly admits, 8; L1 ef7172974 rejects, 2: `arg#0 is expected to be non-NULL`; never executed ([control/CSVs](../../archive/experiments/u-imports/atomic-bitwise-20261011.md)) |
| Invalid global argument, correct BTF | Reject, 2: `Caller passes invalid args into func#1` |
| Qualified field read/write, trusted or untrusted parent | Reject, 7: `access user memory` / `access percpu memory`; qualifiers previously erased, negatives never executed |
| Qualified pointer passed to ordinary untrusted global | Reject, 7: `arg#0 has incompatible address space`; walk-only repair still admitted, never executed |
| Primitive/void pointee read or call across user/per-CPU spaces | Six unsafe admissions before repair, never executed; all nine qualified cases now reject (`access user/percpu memory` / `arg#0 has incompatible address space`), four ordinary reads/calls still admit ([control/CSVs](../../archive/experiments/u-imports/qualified-primitives-20261011.md)); canonical-config native tags reproduce/pass the same 15 cases without a fixture ([messages](../../archive/experiments/u-imports/canonical-qualification-20261011.md)) |
| Correctly qualified global formal receiving an ordinary pointer | 24 unsafe admissions, never executed; L1 9613b4be0 rejects wrong spaces / unmodeled RCU formals. Matching per-CPU pass admits, direct template read rejects; eight ordinary contracts remain ([34 cases/messages and differential](../../archive/experiments/u-imports/qualified-arguments-20261011.md)) |
| Live RCU / acquired reference passed through a trusted global writer | L1 9613b4be0 incorrectly admits publication into ordinary `task_struct.last_wakee`, while direct stores reject; never executed. L1 abcf8e9b6 rejects both calls: `arg#1 modeled lifetime cannot be erased at global call`. Two untrusted read-only borrows still admit ([cases/messages and separate-native differential](../../archive/experiments/u-imports/qualified-arguments-20261011.md)) |
| Original per-CPU template alias / same object after CPU selection | Reject, 2 / admit, 7; actual linker section preserves alias address space ([20-case matrix and production replay](../../archive/experiments/u-imports/qualified-loads-20261011.md)) |
| Loaded pointer into global `task_prio` | Untrusted contract admits, 9; trusted rejects, 3 after conservative nullable reload |
| Canonical LRU, includes list add/del | Reject, 29: `R1 invalid mem access 'ptr_or_null_'` |
| Canonical hlist add / delete | Add rejects, 21: `R4 pointer arithmetic on ptr_or_null_ prohibited`; delete unresolved `kfree`, no verifier verdict |
| Canonical rbtree insert / erase | Reject, 9/16: `R3/R4 invalid mem access 'scalar'` from integer parent addresses |
| Original-storage per-CPU struct read/write | Admit, 4/5; load controls only |
| Current-task helper / actual slot | Helper admits, 9; slot rejects, 4: `R1 invalid mem access 'scalar'` |
| Scalar CPU slots | Reads admit, 4; writes reject, 3: `R0 cannot write into rdonly_mem` |

### Per-CPU helper counterexample and correction, 2026-10-11

A load-only control stored NULL through the typed area, then called
`get_current_task_btf` and wrote task priority. It **admitted 8 processed
instructions**, although the helper would present NULL as non-null. It was
never executed. Making ordinary reloads nullable did not protect that other
reader. The selected field obligation above now rejects the NULL store
before the helper, without changing read typing or inserting source checks.

| Additional control | Final verifier result |
| --- | --- |
| NULL then helper / NULL then ordinary reload | Reject, 4: `immediate is not a nullable null pointer` |
| Actual non-null task producer stored to slot | Admit, 8; load only |
| Maybe-NULL slot value stored back | Reject, 5: `nullable value for nonnull field` |
| Unchecked ordinary slot reload used as destination | Reject, 5: `R0 invalid mem access 'ptr_or_null_'` |

[All 29 before/after slot verdicts](../../archive/experiments/u-imports/percpu-area-effects-20261011-slots.csv)
include original scalar/bounds/authority/type cases: final **3 admit / 8
reject**. Host initializer diagnostics bind original `init_task` but refuse
NULL/integer initializers; those are binding refusals, not verifier verdicts.
The five-family differential executes only valid private data; no actual
current-task or preemption state is modified.

## Implementation and remaining obligations

Kernel **`094d11884` is pushed**: generic stored-value/lifetime checks,
per-function L1 authority, conservative nullable reloads and RCU field contracts.
The eleven-instruction RCU publication counterexample now rejects directly and
after an ordinary parent walk. The private execution fixture stays outside the
kernel gitlink. Earlier real-LRU matches do not establish strict admission.
[Historical controls](../2026-10-10-memory-model-strict-control-history.md).

[C++ writer accounting](../../archive/experiments/u-imports/pointer-field-facts-20261010.md)
visits all 20,965 canonical functions and resolves 2,824 pointer slots, including
NULL stores/initializers and conservative unresolved writers. Effective facts
remain nullable: **no read promotions**. Named write sets bind to final global
records before load. Fixed-array destinations keep original source bounds
checks; LRU reaches its unchecked nullable destination and rejects at 29.
[Compiler-to-loader evidence](../../archive/experiments/u-imports/load-authority-20261011.md)
retains 12 admits / 38 rejects / two unmeasured prerequisites. Construction,
publication and tagged-parent proofs remain open.

[Returned-object writer accounting/CSV](../../archive/experiments/u-imports/allocator-writer-layout-20261013.md)
recovers the original record layout when a constructor returns one exact
opaque call result or NULL, with the complete source/native return type
checked. Its field stores enter the writer tables, while every unmodeled
allocation/alias remains unresolved. Both per-CPU chunk constructors now
record their possible-NULL metadata-array stores; neither establishes a
published non-null field. The [returned-field summary/CSV](../../archive/experiments/u-imports/returned-field-progress-20261013.md)
selects direct returns of that same root and root/NULL return PHI edges,
retaining writes and calls after the merge. Failure returns supply no object's
field guarantee; the root may still be nullable. Seven/six allocator field
results remain unresolved because later calls may write the slots. All-writer,
lifetime, exclusive construction and publication obligations stay open.
No read promotion or annotation is added.

[Source-call field effects/CSV](../../archive/experiments/u-imports/source-field-effects-20261013.md)
preserve an established sequential field value only when exact source writes,
mapped to actual caller storage, exclude the slot. Unresolved loaded-child
aliases and opaque allocation validity remain unknown. The allocator caller's helpers preserve
its metadata pointer slot, but its incoming nullability, metadata ranges,
lifetime and publication are still unproved. Every effective field remains
nullable; no concurrent read guarantee follows.

The [actual-storage construction control/CSV](../../archive/experiments/u-imports/mapped-construction-20261013.md)
uses that same source-call analysis when instantiating a constructor at a
direct call. Exact offsets map to the actual caller's stack or defined global
objects; exclusions between those objects check the complete write bounds. Formal noalias
does not separate aliased actual arguments. Loaded children, opaque producers,
overlapping writes and the queried object's lifetime end remain unresolved.
This supplies a sequential value only; it does not establish a linked phase
or authorize a non-null field read. Both allocator constructors retain their
unresolved metadata-array guarantees.

[Initializer field effects/CSV](../../archive/experiments/u-imports/initializer-field-effects-20261013.md)
forward a source pointer cell only when MemorySSA finds its exact reaching
pointer store and the complete helper preserves that cell. The preservation
check is inductive and forwards only that one candidate cell. Actual caller
return noalias plus an explicit source NULL check can separate an allocation's
writes from another object's slot; this is a source address fact, not verified
bounds, pointee type, non-null field or modeled lifetime. Re-evaluated loop
allocation roots, partial/atomic/volatile writes and unknown intervening
effects refuse. The actual metadata initializer now preserves `md_blocks`,
but later constructor calls remain unresolved and effective reads stay nullable.

[Callback buffer requirements/CSV](../../archive/experiments/u-imports/callback-buffer-regression-20261013.md)
preserve the existing numeric writable-object ABI before stores are outlined.
Every call still checks non-NULLness and the complete incoming extent; NULL
and undersized callers reject. These generated argument requirements infer
neither a non-null pointer field nor allocation lifetime.

[Typed object readers](../../archive/experiments/u-imports/typed-object-arguments-20261011.md)
emit actual untrusted global BTF contracts; canonical reads match 64/64
separate-native results. Loaded task pointers pass the untrusted `task_prio`
contract; typed writers still meet conservative destination restrictions.
[Private pointer spills](../../archive/experiments/u-imports/private-pointer-spills-20261016/analysis.md)
retain that typed read interface when a source pointer is saved in a complete
pointer slot of a fixed local argument frame. The frame may link to other
local frames and reach checked native calls; IR reloads, external publication,
integer observers and unknown consumers keep their existing lowering. This
does not infer a stored reference or lifetime. Source instructions, NULL
branches, native call checks and field-write authority remain unchanged.
[Intermediate CPU/effect controls](../2026-10-10-memory-model-strict-control-history.md#intermediate-cpu-bindings-and-effects-2026-10-11)
retain their original messages and differential scopes.

[Original-area effects and all CSVs](../../archive/experiments/u-imports/percpu-area-effects-20261011.md),
L1 **`36cb76d35`**: compiler symbol bindings and exact write tables now use
one native section root plus source offsets, including scalar CPU fields.
All 77 instruction controls pass; five families match **5,120/5,120** private
record effects against separate original Linux. Canonical `bpf_preempt_disable`
independently admits (9 instructions, two globals); completed WK `175901Z`
now admits and closes it after corrected authority transport
([readback/CSV](../../archive/experiments/u-imports/wk-175901-readback-20261011.md)).
`_prb_read_valid` emits but has unresolved callees;
`copy_from_kernel_nofault` still stops at an incoming-register barrier.
Cmpxchg, dynamic/remote/allocation producers and phase proofs remain open. The
earlier GCC qualifier matrix used a removed metadata fixture; the canonical
Clang configuration now verifies native tags without it. [Loaded GS operands
and messages](../../archive/experiments/u-imports/percpu-operands-20261011.md) now emit
constant source offsets through loaded/formal pointers: static typed read/update
controls admit, missing/other-function authority reject, and 1,024 reads match
separate native GS execution. [Qualified global control and all messages](../../archive/experiments/u-imports/percpu-global-contracts-20261011.md)
uses the same pointee/offset checks after exact address-space matching, retaining
qualifiers in actual and independent entry states. L1 **5c4c21634** admits
trusted CPU read/update and global-to-global reads; scalar/NULL/wrong-pointee
current-task stores, missing/other-global authority and direct template reads
reject. Canonical Clang passes **77 cases (21 admit / 56 reject)** and **3,072**
separate-native read records; literal NULL rejects `NULL violates read-side
nonnull field`. Matching image refresh is queued for WK. GCC
also passes 62 required cases; its 15 unqualified primitive diagnostics do not
validate native tags. Untrusted globals cannot select writable CPU objects.
[Canonical SRCU field identity](../../archive/experiments/u-imports/srcu-authority-20261011.md)
now resolves both counter destinations from its complete source declaration
when native optimization removed the VAR. Its real KVM object still stops
before verification on the static-call extern; no admission or execution is proved.
The core zone index and remote scalar-delta regressions remain open. Keep those
as required proofs, with no inserted source checks, new annotations or promotions.

[Matching-L1 remote replay and CSV](../../archive/experiments/u-imports/remote-regressions-matching-L1-20261011.md)
confirms both failures with the actual WK `175901Z` units, loader and authority
table: `init_cea_offsets` rejects scalar addition to `map_value` at instruction
139; `nr_processes` rejects addition to `percpu_ptr_` at 140. Neither is executed.
A bounded possible-mask index still needs an allocated, live remote-object
producer; no unchecked non-null fact or source guard is introduced.

[Template-address correction and CSV](../../archive/experiments/u-imports/cpu-template-addresses-20261011.md)
finds `_cea_offset` still addressed copied BPF map storage despite its native
BTF binding. Remaining per-CPU addresses now use the original section root
plus the matching field offset after GS lowering, retaining source-effect
metadata. Both remote bodies still reject scalar delta addition: **zero gains**,
no execution of either body, no allocation/NULL/lifetime promotion. The existing
valid GS path matches 1,024 separate-native records; annotations +0.

[GS exchange-add control/CSVs](../../archive/experiments/u-imports/percpu-xadd-20261011.md): 80 load controls pass (62 admit/18 reject), the source global independently admits, and 1,024 separate-native records match both old values and complete effects. Missing/other-global authority and invalid templates still reject; annotations +0. Indexed core lock-array stores remain unproved. Matching libbpf is required to deliver the pre-load authority table.

Typed JIT reads can yield zero where native Linux faults or exception recovery
retains a sentinel. Valid-object differentials do not resolve that semantic
difference. WK `001808Z` screened 4,216/20,965 potentially relevant first failures
(20.1%), **not predicted admissions**; overlapping blocked closures cannot be added.
[Earlier options](../2026-10-10-memory-model-before-store-control.md).

[Nested source CPU indices/control and CSV](../../archive/experiments/u-imports/cpu-finite-indices-20261011.md):
finite boolean/select trees dispatch at the original GS instruction using
only source conditions, exact BTF offsets and existing write authority.
Canonical `account_system_time` and its real callee independently admit on
matching L1; 1,024 separate-native family records match. Arbitrary/out-of-object
indices still reject; no NULL, lifetime or phase fact is inferred. Annotations +0.


[Unsigned pair progress/control and CSV](../../archive/experiments/u-imports/scalar-pair-progress-20261011.md):
source integer ranks and pure contracted scans give **one focused `gcd` gain**
and **4,466** separate-native KVM matches. Their scalar helpers grant no
pointer, NULL, allocation, lifetime, field phase or write-authority fact.
Annotations +0; both remote CPU-offset regressions and the core zone producer
remain open. Next containing WK full run pending.

[Remote producer construction screen/CSV](../../archive/experiments/u-imports/percpu-producer-writers-20261011.md):
the original unit-offset pointer is published before the allocation base, then
the CPU relocation table is filled. A non-NULL field alone cannot certify the
completed phase. The possible-CPU mask has 103 unresolved storage escapes;
this host query proves neither all its writers nor allocation lifetime.
Choice: retain scalar deltas and nullable remote results until construction,
CPU validity and lifetime are checked. No annotation, promotion or guard added;
both regressions remain open, no new KVM or admission claim.

[Typed template stores and compiler facts](../../archive/experiments/u-imports/cpu-pointer-stores-20261011.md)
now preserve constant-field GS writes through loaded/formal pointers using the
existing single-instruction store descriptors. The exact footprint carries
both destination identity and the actual stored value into pointer-writer
accounting, including literal NULL; a widened scalar operand does not widen
the write. Dynamic offsets and numeric producers remain unresolved, and all
inferred effective nullability stays conservative. No annotation was added.

[Typed instruction-result destinations/control and CSV](../../archive/experiments/u-imports/instruction-pointer-writers-20261012.md) recover exact source write fields through lossless full-width r0 integer-to-pointer conversions, checked against the native FUNC pointer return and argument prototype. Original nofault clears its task-counter authority stop in a same-object KVM pair, then rejects its nullable trusted fault-read input. The balanced counter control matches 1,024 separate-native records; forty-six host controls pass. Layout recovery supplies no value, lifetime, non-null or phase fact; all field reads remain conservative, annotations +0, original admission gain 0, containing WK check pending.

[Source-stage follow-up/CSV](../../archive/experiments/u-imports/source-instruction-writers-20261012.md) recovers the same destinations before lowering by sharing the exact GS decoder and checked symbol/initializer binding. The first containing WK check had six-hub delta 0/0/0 and exposed this earlier stage gap. Source-table KVM controls clear the counter store, 59 host controls pass, compiler output stays identical and 1,024 fresh separate-native records match. No pointer value, phase, lifetime, non-null read or new annotation is inferred; original gains 0, next containing check pending.

Source write authority follows each operation's actual storage span before
instruction lowering. The shared MC decoder supplies a locked bit update's
address and word width; a register index must be a proved constant inside
that word. Scalar union access requires every alternative to be pointer-free.
Bitfield access reuses the source mask proof for the current cell, complete
changed fields and preserved other bits. A fixed literal-zero fill records
its explicit source byte span, including adjacent scalar fields and record
padding, while retaining complete pointer slots. Mixed pointer overlays,
partial pointers and unknown extents remain refused. An ordinary scalar store alone
supplies no padding permission. These declarations supply destination authority
only; member access remains a separate verifier check. Every actual store
still passes L1's type, value, nullability, address
space and lifetime checks; no field read is promoted. The
[complete three-function check/CSV](../../archive/experiments/u-imports/scalar-storage-authority-20261014/analysis.md)
gains two independent bodies/full loads with unchanged ELFs and2,048 matching
separate-native records; containing WK acceptance remains pending. Annotations+0.

[Embedded helper writes/CSV](../../archive/experiments/sch-file-link/embedded-writes-20261016/analysis.md)
also retain the coordinates of a containing object across a direct compiled
call. The compiler translates only the helper's actual written span when the
call's constant argument identifies that exact complete embedded BTF record.
Equal-sized nominal alternatives, unions, overlapping/partial members and
unknown addresses establish no containing-object declaration. These rows live
only in the object's load-time write table; ordinary writer facts and source
instructions remain unchanged. No caller's unrelated writes are transferred,
and pointer values, trust, bounds, lifetime and writability remain separate
verifier obligations.

A missing or optimized native function signature does not remove the source
function's writes. Its physical formal or original return may instead identify
one complete, matching source record layout. A returned storage root must be
the same direct call result, or NULL, on every source return. The existing
object-layout comparison checks embedded fields and nominal pointer targets;
unused pointee layouts are checked when accessed, rather than required to name
an outer scalar write. Any retained native return must name the same record.
This recovery describes destinations only;
pointer-field inference keeps that writer's lifetime and nullability unresolved.
The compiler also retains separate ordinary scalar stores when combining them
would cross a native BTF field boundary, for both argument objects and exactly
matched native symbol storage. It preserves their existing widths with LLVM
volatile stores, without adding accesses, fences, atomicity or pointer facts;
existing atomic/volatile operations remain intact. Widening the authority row
alone is insufficient: the stock field-boundary check still rejects a crossed
field. For splitting or merging inside an allowed scalar region, the loading
table may describe another machine width only when every byte is already in
that function's source write set for that exact native type. Padding, pointer
slots, unsupported bitfields/unions and coverage gaps remain excluded; ordinary
writer/nullability tables do not consume these width descriptions. The
[complete width comparison](../../archive/experiments/u-imports/store-widths-20261018/analysis.md)
checks100 saved authority failures, advances5/admitted4/lost0 and links one new
original, without strengthening a field read. The [complete source-write check/CSVs](../../archive/experiments/u-imports/source-write-completion-20261014/analysis.md)
records the original narrow-store repair and its remaining obligations.
Short constant nonvolatile fills also retain known scalar boundaries before
machine store selection. Only complete literal-zero union words whose every
pointer alternative is fully covered become explicit representation stores;
partial/packed pointer words stay opaque. This describes the source bytes,
not a field-nullability or stored-pointer fact. Existing L1 value and per-function
write checks still apply. [Bulk-initializer comparison/CSV](../../experiments/eval/overhead/typed-bulk-initializers/analysis.md)
records matched0/2→2/2 body admissions and separate-native entry/workload checks;
whole-image acceptance remains pending, with zero annotations.
The [returned-storage check/CSVs](../../archive/experiments/u-imports/source-return-storage-20261014/analysis.md)
clears one additional write stop in that seven-function group, with zero new
admissions: the original global function then rejects its typed pointer return.

## Second extension: kfunc-style contracts for global functions

Approved by the maintainer on 2026-10-12 ("去做"). Calls between compiled
global functions may declare the verifier's kfunc argument contracts
(`__sz` pointer and byte-count pairs, nullable and non-null, trusted,
acquire and release). The existing kfunc checking code checks every call;
the callee is verified assuming the contract. Compiled functions are never
registered as real kfuncs. The bulk copy in `_copy_from_user` and
`copy_from_kernel_nofault` becomes one KOperation (the REP MOVS instruction)
with a `dst, src, len__sz` contract. Like the typed-store rule, it only adds
checks, is generic and upstreamable, and changes no verifier budget.

[Required typed native inputs/CSV](../../archive/experiments/u-imports/native-trust-contracts-20261014/analysis.md) carry an unchanged formal’s unconditional native consumer requirement into checked global `arg:trusted` contracts and through global forwarders. [Source NULL contracts/CSV](../../archive/experiments/u-imports/nullable-trusted-forwarders-20261014/analysis.md) retain `arg:nullable` when all uses are closed forwarding/NULL comparisons and every required non-null use has the source’s dominating non-null edge. Every caller supplies a matching trusted pointer or NULL; this is a checked precondition, not all-caller trust inference. Native synchronization annotations/calls remain unchanged and grant no context or lifetime. [Checked embedded inputs/CSV](../../archive/experiments/u-imports/embedded-native-arguments-20261014/analysis.md) retain the complete enclosing description when the native consumer receives an ordinary embedded structure at a checked constant nonnegative byte offset. The source formal selects only its ordinary pointer description; RCU/per-CPU qualifiers remain separate. These are caller obligations, not inferred caller trust or stored-field lifetimes. At checked nullable calls, pointer selection uses branches and a private spill so code generation retains each existing capability. Address-only opaque inputs receive the actual native description; fields, qualified/optional native inputs and explicit contracts retain their checks. Kernel215e4ffe8 rejects nonzero scalar typed arguments and retains precision on NULL acceptance, correcting an observed invalid-caller execution; later invalid controls are load-only. The complete29-function group still gains0 with its untyped callers; original dput admits under a valid NULL test caller, and2,048 mixed NULL/current-task records match separate native Linux. Safety annotations+0/total1; actual caller, field/phase and modeled transfer proofs remain open.

[Direct CPU native calls/CSV](../../archive/experiments/u-imports/cpu-storage-calls-20261015/analysis.md) place the unchanged native call behind a checked compiled global input only when every pointer argument comes directly from original-layout typed CPU storage through constant nonnegative offsets. The caller supplies the exact BTF record/member; the native consumer is checked independently. Loaded pointers, incoming formals, maps, special native contracts and KOperations stay excluded. The complete current ownership17 pair gains mlock_drain_local (new1/lost0); perf_event_task_tick clears its direct CPU argument but still rejects a loaded pointer. No new native registration, kernel rule, annotation or execution claim. [Call-attribute isolation/CSV](../../archive/experiments/u-imports/cpu-call-attributes-20261015/analysis.md) shares a compiled native forwarder only for the same target and complete call-site attribute list; different callers retain separate bodies and their own promises. The complete17 pair retains1 admission, new0/lost0; the old compiler fails the distinct-attribute host counterexample.

The [storage argument composition/CSVs](../../archive/experiments/u-imports/ownership-extension-20261017/analysis.md) extends that checked interface to a direct global formal beside permanent kernel storage when its complete source/native pointer layout and all retained arg:trusted descriptions agree. Nullable entry contracts retain their source use guards;other roles,loaded pointers,interior values,local functions and inconsistent descriptions remain excluded. Both compiled interfaces and the native call are independently checked. This adds no field trust/lifetime fact or write permission. The complete740-body scoped comparison advances16/admitted15/lost0,retaining17 admissions;four normal-pipeline pairs also gain admission. Generated hints/read promotions remain0.

The [embedded-lock requirement comparison/CSVs](../../archive/experiments/u-imports/native-forwarding-20261015/analysis.md)
extends this allocation-requirement analysis through pointer-free union
storage for scalar-only native consumers. Every union alternative must be
pointer-free. This derives a stronger checked contract on the complete
enclosing source object; it establishes no active arm, loaded-pointer fact or
field permission. Original source layout, constant offset, native prototype
and caller checks remain required. Typedef pointer spellings that reach the
same exact unqualified BTF record identify one requirement; distinct enclosing
record IDs remain ambiguous. Pointer-bearing consumers, pointer overlays,
qualified members, arrays, padding and unresolved offsets remain excluded.
The complete17-function ownership group gains0 admissions and loses0;
add_wait_queue clears the lock argument check and reaches its nullable list
reload. All17 source operations, complete machine bodies and writer tables
match. Sixty-five host controls, three invalid caller refusals and512 separate
native/BPF lock observations pass; source link phases remain open.

The [scheduler guarded-consumer replay](../../archive/experiments/sch-file-link/forward-contracts-20261016/analysis.md)
composes these same requirements after native/provider binding. Guarded uses
may compare addresses and pass a fixed embedded member, provided the shared
source-edge proof establishes the original input's non-NULL edge at every
required use. Equality supplies no type or lifetime fact. Loaded pointers,
unmatched offsets, escapes and explicit untrusted contracts remain excluded.
Existing bounded-memory interfaces stay intact for pointer-free consumers;
their actual native calls still undergo verification. The complete enclosing
requirement is checked at every caller. Five original scheduler entries newly
link, all267 residents remain unchanged, and source BPF instructions and owner
rows are preserved. Two remaining callers still refuse their callback/key
contracts. No kernel rule, field annotation, budget or runtime check is added.

The [checked provider replay](../../archive/experiments/sch-file-link/provider-abi-20261016/analysis.md)
also composes existing compiled globals' exact trusted/nullable profiles through
complete matching objects or fixed members. Their real callers acquire the
same checked requirement. Private argument packets are reconstructed from their
original SSA pointers before provider linking; equal pointer register lists do
not establish that mapping. Native import cannot discard an unresolved packet
interface. Cputime's subsequent embedded-field authority and loaded-pointer
trust refusals remain: a composed input contract supplies neither fact.

[Global scalar maxima/CSV](../../archive/experiments/sc-static-calls/GLOBAL-SCALAR-20261013.md)
extend this same paired contract with `arg:max:N` on 32/64-bit integers:
every ordinary caller proves the complete physical register lies in `0..N`,
and the independently verified callee receives that range. Unsupported
callback/freplace entries reject. The compiler transports an imported native
maximum only through unchanged formal operands; source bodies and budgets
stay unchanged. This can strengthen a global's precondition, so actual callers
still require their own checks. The measurement entry checks its volatile
input rather than substituting a constant.

[Initial implementation and CSV](../../../experiments/v-verifier/BUFFER-CONTRACT-20261012.md): shared size checks validate every global caller; opaque callee buffers forward only the original base and unchanged count to a checked REP consumer. Direct body accesses gain no dynamic extent, user-address inputs remain values, and unsupported callback/freplace preconditions reject. Twenty-nine load controls and 8,192 separate-native REP pairs pass. Original copy-hub fault stores, width tails and user-address instruction contracts still require source-faithful lowering; [WK’s candidate two-hub check/CSV](../wk-runs/wk-hubs-20261012T084209029686Z.md) checks both bodies with +0 admissions: nofault stops at current-task field authority, user copy at suffix arithmetic on its opaque nullable destination. The next containing full run remains pending.

[Checked suffix consumer/CSV](../../../experiments/v-verifier/BUFFER-SUFFIX-20261012.md): one REP STOSB accepts the original buffer/count plus a scalar offset/count window, checks both bounds without overflow and fences before forming its address. It returns no pointer alias and adds no verifier relation or budget. The compiler chooses it only after proving an unsigned suffix. [Unsigned count-result facts/CSV](../../../experiments/v-verifier/UNSIGNED-COPY-COUNT-20261012.md) check every return of the real translated callee, including guarded decrements and fault residue, and follow the unchanged count through the actual protected target and both result arms. A parameter attribute transports that numeric fact; it adds no verifier range or pointer authority. Unsupported results remain unmatched. Forty-five KVM loads, seven initialized windows and 8,192 separate-native pairs pass; copy-hub/full-run acceptance remains pending.

[Original-width MOV windows/CSV](../../../experiments/v-verifier/BUFFER-MOV-20261012.md) preserve nofault's actual load widths, exception results, address seeds and ordinary destination stores. Each single instruction takes the checked original base/count plus a scalar offset; it checks its window and fences before forming the address, with no returned pointer alias. Cursor conservation and unsigned remaining-count guards are separate source proofs. User-address inputs stay values. The valid-span differential matches 16,384 pairs; original hub and containing full-run admission remain pending.

[Copy register contracts/CSV](../../../experiments/v-verifier/REGISTER-COPY-20261012.md) follow exact integral cursor/count conservation without promoting integer addresses to kernel pointers. Imported register-ABI bodies keep separate caller-derived user/kernel argument roles: each kernel span forwards its original count unchanged, while a user address carries no readable or writable span. Directional variants retain the complete compiled body, original pointee and physical signature; user-address formals carry the exact logical user domain; unknown or conflicting contexts keep the original callee. This supplies neither a user limit nor a faulting-access contract. The observed unbound runtime patch now refuses rather than executing its placeholder; WK withdraws the earlier scoped caller admission. User instruction contracts and source-faithful captured-cell initialization remain open; WK owns admission measurement.

[Constructor field postconditions/CSV](../../archive/experiments/u-imports/constructor-postconditions-20261012.md)
add the compiler's sequential normal-return value analysis as an input to
construction/publication proof. It reports exact instances, source values and
possible clobbers; it grants no field read fact or pointer lifetime. The real
ring constructor's descriptor/info/data postconditions remain unresolved,
while the zone's boot initializer supplies two nonzero source-address results.
Dynamic setup/reset, checked callers and publication remain open. Twenty-five
host controls, 31 compatibility controls and 2,048 separate-native private
constructor observations pass; all existing tables remain exact. Annotations
added 0, total 1; no original admission gain, WK containing check pending.

[Image argument nullability/CSV](../../archive/experiments/u-imports/image-nonnull-20261012.md)
computes grounded caller facts before extraction and emits checked global
`arg:nonnull` contracts while preserving source NULL branches and other argument
roles. LLVM MC accounts for physical calls and symbol/address uses, including
raw executable bytes; unresolved exported interfaces remain open. The linked
source reports 813 candidates, not 813 admissions. The generic kernel contract
accepts `arg:untrusted` with `arg:nonnull` only after checking an actual non-null
pointer, address space and matching pointee. Probe-only NULL casts and old
untrusted arguments cannot establish that precondition; no trust, lifetime,
field read promotion or write permission follows. Source NULL branches include
Boolean selections only when every feasible arm reaching the observed edge
implies the exact value's NULL check; unchecked arms and different reloads
remain unproved. Arguments, stored-value and normal-return address candidates
share that source implication rule. [Conditional-check evidence and CSV](../../archive/experiments/u-imports/null-select-20261012.md)
record fourteen additional source formals, no field promotion and zero measured
original admission gains; next containing WK acceptance remains pending.
A NULL arm inside a pointer PHI or selection remains a valid original
alternative: an exact source NULL check can refine the joined value, while
an unchecked join or NULL-based arithmetic stays unproved.
Loop-carried pointer joins use the same source-origin graph for calls and
stores: every alternative must be eligible and every node must reach an
established source leaf. This establishes origin only; a source NULL proof
or checked caller fact is still required, and incoming-edge proof cycles
cannot seed non-nullness. Integer addresses, poison, undefined values and
unrooted cycles refuse. [Cyclic-pointer evidence/CSV](../../archive/experiments/u-imports/cyclic-pointer-20261013.md)
records ten additional argument contracts and zero field read promotions;
construction, publication, pointee and modeled lifetime checks remain required.
[NULL-join evidence and CSV](../../archive/experiments/u-imports/null-joins-20261012.md)
record the shared argument/field-origin repair, fourteen further source
formals, zero field promotions and pending WK admission measurement.
The source condition choosing a pointer also guards that exact selected arm.
For `p ? p : &fallback`, the true arm has the source's non-null comparison
and the false arm has a real object address. Every feasible arm must have its
own evidence; another pointer, a later reload, NULL or an unchecked Boolean
alternative cannot inherit it. The original condition, arms, stores and calls
remain unchanged, and L1 checks the resulting global contract at every call.
[Selected-pointer evidence/CSV](../../archive/experiments/u-imports/selected-pointer-20261012.md)
adds seven source argument candidates and zero original admissions. Source
field candidates remain separate from checked construction/publication facts.
Forty-seven argument,
29 assembler and 13 emitter controls, 31 KVM load controls and 2,048
separate-native source observations pass. Ring construction and zone/copy
caller closure remain open; annotations added 0, total 1. WK containing
acceptance remains pending.

[Actual constructor calls/CSV](../../archive/experiments/u-imports/construction-calls-20261012.md)
instantiate exact normal-return field values using defined caller storage and
complete checked write footprints. Unknown/crossing writes and opaque
allocations remain possible clobbers. The real ring's descriptor/info/data
fields remain unresolved; no construction, linked/deleted phase, lifetime,
publication or reader fact follows from a sequential value alone. Fifty-five
helper, eight product, 25 constructor and 31 field controls pass with unchanged
default tables; 2,048 fresh separate-native private observations match.
Annotations added 0, total 1; no original gain, WK acceptance pending.

[Original member equality/CSV](../../archive/experiments/u-imports/address-equality-20261012.md)
adds a bounded source proof for constant containing-object offsets after a
dominating equality to a known member. Invalid/variable/wrapped offsets refuse;
source instructions and all actual caller checks remain. Sixty-five argument
controls and 2,048 fresh separate-native records pass. Canonical candidates
remain 813; zone indices/physical callers and ring phases remain unresolved,
with no original gain or annotation. Containing WK `a50c7c3eedf0` reports
0/0/0 on its older image; new-kernel contract acceptance stays separate.

[Closed global pointer cells/CSV](../../archive/experiments/u-imports/global-pointer-cells-20261012.md)
feed the same checked caller inference after initializer/every-writer, address
escape and memory-effect closure. A NULL writer invalidates all load facts;
scalar pointer bits acquire no verifier pointer type. Fifty-six cell and nine
integrated controls plus 2,048 separate-native checked returns pass. Real `prb`
machine writers and the zone's unchecked nullable CPU allocation remain open;
no field promotion, phase/lifetime grant or annotation follows. Original gains
0. Containing WK `2f4447144e1d` reports0/0/0 and no diagnostic changes on
its older image; the new kernel pair remains separately measured.

[Checked enclosing arguments/CSV](../../../experiments/v-verifier/CONTAINER-ARGUMENTS-20261012.md) extend ordinary trusted global pointer contracts with `arg:offset:N`: every caller must supply the declared enclosing BTF object at that exact constant interior offset. The independent callee retains that object and offset; ordinary access bounds, trust and lifetime checks still apply. Source embedded-member relationships and matching image layouts supply the compiler description, without executable casts. Callback/freplace contracts and incompatible images are excluded. Three rejected rotate callbacks have six source candidates; original admission remains pending WK. The generic KVM protocol matches 2,048 separate-native cases and invalid offset/context/type controls reject; a specialized scalar control rejects direct memory access.

[Compiled interior argument composition/CSVs](../../archive/experiments/u-imports/interior-object-contracts-20261017/analysis.md) subtracts an existing consumer's checked enclosing offset from the caller's constant source member offset, then reuses the complete incoming-object layout comparison. Resolve one ordinary native record from its parameter storage layout; unused stored-pointer target definitions add no incoming offsets. Only real compiled definitions supply this requirement. Every caller must satisfy the resulting checked input; loaded pointers, dynamic/negative addresses, ambiguous records, incompatible qualifiers and special contracts remain unresolved. Source instructions, NULL guards and field authority remain; no lifetime is inferred for a field. The55-root scheduler comparison changes13 input contracts, recovers one own-body admission and advances eight caller graphs with zero losses/new links.

[Retained fixed-memory calls/CSVs](../../archive/experiments/u-imports/required-memory-inlining-20261017/analysis.md) extend ordinary typed-storage writer inlining to retained minimum-memory extents. Compose checked input requirements before this late inlining, then reconcile exposed original operations; early linking keeps its prior behavior. Preserve actual addresses and existing source write declarations, including native embedded-object coordinates. The full29-root scheduler class advances10 and gains one own-body admission with zero losses; its new body already runs in RT's separate graph, so new links remain0. NULL accesses, stored-value lifetime, return types and remaining consumer contracts still reject normally. The [loaded-storage extension/CSVs](../../archive/experiments/u-imports/loaded-storage-calls-20261017/analysis.md) also selects the actual helper for described loaded/returned/merged pointer values, or the default ordinary memory interface of a complete unannotated C pointee when no explicit extent exists. Descriptions choose inlining only; they add no verifier pointer fact. Explicit parameter/type/function contracts and invalid/zero extents retain their boundaries. Its complete29-root replay advances2/admitted0/lost0, preserves all8 own-body admissions and adds0 links;2,048 separate-native private-storage cases match.

The [inferred input repair/CSVs](../../archive/experiments/u-imports/writer-entry-contracts-20261018/analysis.md) composes a scalar-member native consumer with an already inferred pointer-bearing parent interface. A retained byte extent cannot substitute for that checked nominal input. Ordinary scalar buffers and explicit source contracts keep their existing roles; every caller must meet the resulting object requirement. The two unlock copies recover admission with identical source bodies, executable sections and authority. No field read or lifetime fact follows, and native entry delivery still refuses.

The [scalar-record continuation/CSVs](../../archive/experiments/u-imports/nominal-read-inputs-20261018/analysis.md) also composes a selected nominal read interface for a pointer-free record when it has no bounded-memory role. Conditional forwarding or a preceding call cannot erase the native consumer's object requirement. A retained scalar byte window and an explicit source read contract remain distinct. Every compiled caller is checked against the resulting trusted-or-NULL input; the source NULL checks and all loaded-field obligations remain. This recovers two lost original admissions without changing their bodies or write authority; it establishes no new field invariant.

### Retained CPU-instance NULL comparisons, October16

The [scheduler comparison repair and controls](../../archive/experiments/sch-file-link/cpu-instance-nulls-20261016/analysis.md)
reuse an existing checked original-CPU producer in Linux's scoped cleanup test.
LLVM may retain `offset[cpu] == -ptrtoint(template)` after replacing the actual
address uses with a typed producer. The compiler now expresses that equality
or inequality as the same producer result compared with NULL. The original
branch and its cleanup/error edges remain; no new call or check is inserted.

This applies only to an ordinary offset load from the same persistent native
array, with matching physical and complete source layouts and proof that it
is immutable after initialization. The template must be the exact base of one
complete nominal member of the matching native CPU area; overlapping members,
padding, interior addresses and inconsistent identity/extent refuse. A
checked native-call witness must identify that member's generated original
CPU producer, with its actual BTF return and unsigned CPU parameter. That call
must dominate the comparison and use the same source CPU operand. An existing
non-NULL branch must also dominate it; optimization attributes are insufficient.
Then the producer has accepted the CPU and selected the same permanent object
as the immutable offset. Within-array CPUs beyond the producer’s valid CPU
count keep their original comparison unless that branch excludes NULL.
The existing producer retains its nullable result. This introduces no new
address, pointer capability, lifetime, trust or field-write assertion.

Early storage binding and late native reconciliation share these allocation
checks. Late reconciliation can reuse a producer only after the existing
source-use checks have supplied the required non-NULL branch; it rechecks the
actual immutable offset allocation rather than trusting retained annotations.
[The paired scheduler check](../../archive/experiments/sch-file-link/late-cpu-nulls-20261016/analysis.md)
removes `sched_balance_softirq`'s offset stop and exposes its unchanged write
permission refusal: zero complete graph admissions/new links. Forty compiler
controls and69,120 bounded host pairs preserve return/call/cleanup effects.

Only the replaced operands' trivially dead ordinary chains are removed.
Independent uses and volatile/atomic loads retain their operations; unknown
producers, different CPU operands and non-dominating calls do not qualify.
The34 compiler controls, four actual-input storage controls,8,192 guarded
host comparisons and4,608 unguarded CPU-validity comparisons pass. Real KVM admits and links the original
`wake_up_if_idle`, with identical field declarations; scheduler235/827 and277
bindings together restore in both positive/failure arms. This establishes no
individual hit, Linux state differential or measured per-call cost.

When the real consumer body is retained, a compiler-inferred nominal input
can be exposed as its ordinary accesses at a loaded actual argument. The
compiler preserves the inferred role separately; composition with an explicit
source non-NULL requirement keeps that requirement at the call. Source tags,
qualifiers, every write and modeled lifetime still undergo their normal checks.
The [33-root scheduler comparison](../../archive/experiments/u-imports/field-readers-20261018/analysis.md)
advances two linked-source boundaries and admits no new function; it enables
no field hint or trusted reload.
