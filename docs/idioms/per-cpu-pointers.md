# Per-CPU pointers

## Verifier-native form

A per-CPU object needs genuine per-CPU provenance, such as stock
`PTR_TO_BTF_ID | MEM_PERCPU`. An integer address or read cast cannot create
that kind. Storage type, extent and version belong to its owner.

Stock `bpf_this_cpu_ptr` and `bpf_per_cpu_ptr` describe CPU-selection
contracts. Their input is `ARG_PTR_TO_PERCPU_BTF_ID`; explicit selection
returns a nullable instance view. For a non-struct type, the pinned verifier
returns `PTR_TO_MEM` with the type's resolved size and `MEM_RDONLY`. For an
ordinary struct it returns `PTR_TO_BTF_ID` and folds away `MEM_RDONLY`;
this does not grant field-write authority. Allocated per-CPU structs have
separate `MEM_ALLOC | MEM_RCU` handling, grounded in their allocation contract.
Preserve source CPU-validity conditions.

Selection of a pointer-valued slot and loading its pointee are separate
operations. The canonical `current_task` VAR is an eight-byte pointer slot
in `.data..percpu`, pointing to `task_struct`. Selecting that slot gives a
bounded memory view, not a `task_struct` capability. Reading the word from
that view does not establish its pointee's BTF type or lifetime. A declared
pointer or `percpu` tag cannot turn that scalar into trusted memory.

End-state allocations and selection are compiled owner exports. Their
representation must retain the same extent, CPU-instance and context facts.
A Linux `.ksyms` object is not an implementation of component-owned storage.
If an export cannot preserve the stock kind, the design is unresolved;
an annotation or scalar conversion cannot supply the missing provenance.
An alternative is a compiled owner returning an ordinary bounded instance
capability after proving the CPU selection and lifetime in the same closure.
This can cover scalar CPU-local state without claiming `MEM_PERCPU`.
An array layout alone proves neither CPU identity nor migration exclusion.
The current GS scalar rule below supplies bounded CPU selection; the older
explicit-index pilots remain scoped evidence. Full per-CPU ownership and
kernel execution are unfinished.

## Current whole-image scalar GS rule

The C++ [storage analysis](../../tools/componentizer/idioms/percpu_sources.h)
runs before unit extraction. Every template use must be an MC-decoded GS
memory operand or a closed scalar view selected by `__per_cpu_offset[cpu]`.
The latter becomes a GEP into the same instance array; the source requires a
valid, initialized CPU instance. No index mask, fallback or range fact is added.
Escaping views, unknown offset producers and literal symbol operands remain
unresolved; discarded addressability records have no execution semantics. The [effect lowering](../../tools/componentizer/idioms/percpu_effects.h)
creates one persistent instance array with the source initializer, field
layout and alignment. Stock helper 8 supplies a CPU index bounded by
`nr_cpu_ids`, within the matching image's configured array extent. Selection
is repeated for each operation; entry/re-entry must exclude migration through
the selected operation. Stock pinned program execution supplies this in the
differential test; compiled context entries must supply the same contract.

When a direct callee uses a CPU argument solely to select one static object,
its compiled ABI takes that object's bounded instance pointer instead. Every
call site computes the view, where the stock verifier checks its bounds. The
actual source pointee type and `arg:nonnull` express the persistent array
capability: no trust or reference ownership is invented. Other CPU uses,
address-taken functions and literal assembly callers prevent this ABI change.
Source-object attributes survive extraction for write-authority analysis.

Scalar reads/writes keep their width and volatility. Aligned LOCK RMW and
CMPXCHG32/64 remain one atomic effect. Unlocked local RMW is unresolved:
load/store pairs permit local interruption, while LOCK strengthens remote
atomicity. Pointer-valued slots create no pointee capability. Whole-image
admission is pending; the short rule and differential results are in
[U's status](../../experiments/u-imports/STATUS.md).

## Compiler and runtime responsibilities

LLVM MC lifts GS operands. C++ passes retain storage provenance, CPU index,
access width, NULL branches and slot loads. Selection and accesses remain
in the source context, preserving preemption/interrupt state, migration
exclusion and atomicity. Re-entry cannot switch instance halfway through
an operation.

For a GS-relative read, the proof obligation is that the selected owner's
instance base plus the source displacement names the same field as the
original GS base plus that displacement, on the same CPU at that instruction.
Preserve each individual read: caching repeated counter reads can change
the result if the context changes between them. Defined per-CPU globals
need their source initialization and compiled owning exports, not symbol
resolution against the test bed's storage.

The owner implements allocation, initialization and lifetime as compiled
exports. The compiled runtime supplies context-typed entries, epochs and
same-CPU re-entry. CPU-local machine operations without BPF meanings use
single-opcode KOperations. A code epoch alone prevents neither migration
nor unauthorized field writes.

## Soundness and limits

Select the same source CPU instance at the same execution point, with the
same width and ordering. Do not copy whole objects per call. An invalid-CPU
NULL cannot replace an operation requiring a valid CPU. Added bookkeeping
must not change a source preemption query.

Writes, atomics, explicit-index bounds, instance escape, migration across
steps and scalarized addresses need separate proofs. Read-only selection
does not grant mutable access. Stock kinds alone do not establish an
all-eBPF allocator/export implementation.

For closed read graphs, `btf_type_pass.cpp` follows integral 64-bit address
casts, addition/subtraction and SSA joins through ordinary checked readers.
These operations retain the source's address bits modulo 64 bits; induction
over loop edges preserves the same address at each read. Source CPU selection,
offset-table reads, alignment, volatility and ordering remain unchanged.
Address masks, narrowing, writes, atomics and escapes exclude this lowering.
The stock untrusted-memory readers grant neither writable access nor a
per-CPU/RCU kind; this rule supplies no missing CPU or lifetime contract.

## Closure pilots

`irq_fpu_usable` and `rcu_is_cpu_rrupt_from_idle` are cohort candidates.
Their complete closures need controlled context inputs from compiled
exports, runs on each of four vCPUs, and a separate native oracle under
equal context. The latter reads counters, not RCU pointer lifetime.
No end-state closure proof is claimed yet.
[The pinned-source audit](../../experiments/v-verifier/TYPE-CONTRACT-AUDIT.md)
finds one source body and two defined storage objects for each, with three
and two GS-relative assembly sites respectively. Retaining those definitions
makes IR dependency selection succeed; MC lowering still rejects. The initial
function-only extraction discarded the definitions and is superseded.
[Status](../../experiments/v-verifier/STATUS.md).

## Explicit CPU indices retain the same producer obligation

The source census also has assembly-free leaves `arch_irq_stat_cpu`,
`arch_scale_cpu_capacity`, `nr_context_switches_cpu` and `nr_iowait_cpu`.
Their original IR selects `__per_cpu_offset[cpu]` and adds that byte offset
to a storage base. Eliminating a GS operand therefore does not eliminate
the CPU-instance proof. The eight-entry table needs the source valid-index
precondition; a loaded offset needs its relation to the owner's actual live
instance region, not an arbitrary scalar-to-pointer conversion.

Pinned raw BTF places `irq_stat` and `runqueues` in `.data..percpu`.
`arch_cpu_scale` is an ordinary `.bss` pointer-valued variable, not itself
a per-CPU DATASEC object. Selecting its slot and establishing its loaded
allocation's provenance remain distinct. The native offset table and live
Linux objects cannot supply either contract to an eBPF closure.

The read-only combined source/storage audit is retained in the
[page-address pilot's controls archive](../../experiments/v-verifier/TYPE-CLOSURE-PAGE-ADDRESS.md).
Its initialized tables expand to
address-referenced functions; those conservative dependency totals are
not four small completed callee closures. This is source evidence only:
no CPU-selection export, `MEM_PERCPU` producer, KVM admission or new per-CPU
pilot is established.


## Closed explicit-index read-only pilot

The [capacity closure](../../experiments/v-verifier/TYPE-CLOSURE-PERCPU-CAPACITY.md)
selects the complete original `arch_scale_cpu_capacity` leaf. Its pointer slot
is ordinary `.bss`; the pointee has the source `percpu` tag and is a whole
16-byte `arch_hybrid_cpu_scale`, with capacity and frequency-ratio fields.
The driver constructs eight whole instances from saved source BTF, sets
all eight offsets to their actual stride, and retains the same pointer slot.

The opt-in C++ `ebpfos-private-global-facts` rule proves every cell's actual
constant reaching store before every closed private call. It enumerates all
writers and rejects escapes, volatile/atomic slot observations, unknown
aliases, conflicting values and missing initialization. A complete affine
table becomes the same scalar offset only after every actual index is proved
nonnegative, within the positive pointer-index range and valid for the table.
A pointer slot becomes its real stored capability; pointer-width
addition becomes a non-inbounds byte GEP on it. No check, index mask or
trusted selection wrapper is added. The source key and capacity READ_ONCE
loads, branch and full return remain; BTF describes the unchanged source ABI.

The proof is of explicit selection in an owned region. It adds no L1 service
and creates no `MEM_PERCPU` kind. The initial scalar-field-only fixture is
superseded by the whole-object fixture and excluded from the final totals.
Current-CPU/GS contexts, preemption, migration, public caller contracts,
shared publication, writes and the source owner/allocator remain unfinished.
The related setter's two-field writes are now exercised by the composed
update/query pilot below; this does not complete shared ownership.

## Closed explicit-index update/query pilot

The [update closure](../../experiments/v-verifier/TYPE-CLOSURE-PERCPU-UPDATE.md)
admits `arch_set_cpu_capacity` together with `arch_scale_cpu_capacity`.
The test driver initializes whole BTF-layout instances, then produces both
selected field values through the original setter export and queries them
through the original getter. All 2,048 paired inputs and forty-word states
match a separate native four-vCPU KVM oracle. Canonical stock admission
retains both original bodies and M2's closure evidence join succeeds.

The generic C++ rule now proves every leaf store stays inside a distinct
actual owned object's extent. It can cross such a leaf call while finding
slot initialization, because that call cannot write the recovered slot or
table. Unknown writers, unbounded offsets, atomics and escaping slots remain
excluded. Original volatile stores/loads, arithmetic, field bytes, ordering
and both source ABIs remain. No read-only attribute is invented for the setter.
This adds no L1 operation or stock pointer kind. Shared publication,
allocation, current-CPU state, migration and independent public contracts
remain open; this is a scoped explicit-index pair, not a general per-CPU proof.
