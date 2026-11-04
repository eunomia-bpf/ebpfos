# Historical record before the typed-memory control

The active rule and current result are in [the idiom](../idioms/per-cpu-pointers.md).
This preserves the earlier scope and failed attempts; it is not a rollout rule.

# Per-CPU pointers

## Rule: original Linux areas, typed section base

Linux's per-CPU areas, template addresses, allocation layout and object
locations stay unchanged. The this-CPU selector is one KOperation: the
GS-relative `this_cpu_off` read. Its result needs a capability tied to the
BTF `.data..percpu` extent and live CPU area, not an integer promoted by a
cast. A variable is that area's base plus its BTF section offset; another
CPU uses `__per_cpu_offset[cpu]` with the same template offset. Preserve the
source's valid-CPU precondition and dynamic allocation's separate type,
extent and lifetime. Linux stores a relocation **delta** in `this_cpu_off`:
the actual base is `__per_cpu_start + delta`; retaining the template origin
is necessary for identical machine addresses.

Stock admission must establish the base's pointer kind and bounded extent
at the producer, then check every offset, access width and source type.
Writes use the same source-field proof and writable capability mechanism
as [kernel writes](../idioms/kernel-writes.md); selecting a CPU grants no new field
or pointee authority. In particular, loading `current_task`'s pointer slot
must establish the task pointer's type and lifetime separately. Reads,
writes, RMW and cmpxchg preserve the original volatility and atomicity.

The compiler emits selection and typed accesses; L1 supplies only the
single-instruction KOperation. Compiled context entry/re-entry preserves
CPU and interrupt/preemption conditions through each source operation.
Code switches preserve these live areas; a layout migration quiesces every
user of the section/type, migrates its live instances and publishes all
users in one epoch. Reacquire the base after migration or CPU-changing
re-entry. No per-variable arrays, copied objects or native storage binding
implement this rule.

**Open:** canonical stock four-vCPU KVM rejects the direct DATASEC pointer
contract. No verifier change or replacement representation is assumed.

## Canonical stock control, 2026-10-09

| Control | Admission |
| --- | --- |
| Original DATASEC and its reachable source types (236 variables, 159,040 bytes) | Yes |
| The same BTF plus pointer-to-DATASEC producer prototype | No: `PTR ... Invalid type_id`, BTF load `EINVAL` |
| Existing `this_cpu_off` selection and eight-byte slot read | Yes: `rdonly_mem(sz=8)`, loaded delta `scalar` |
| Write through that selected slot | No: `R6 cannot write into rdonly_mem` |
| Retain template origin, dereference loaded delta as section base, then write | No: `R1 invalid mem access 'scalar'` |

The [control](../../tests/percpu-section-base/control.cpp) uses libbpf C BTF
APIs, the unchanged canonical image `2d3e88d9f` and unchanged limits. Raw:
`results/u-percpu-base-20261009.tar.gz`; summary:
`results/u-percpu-base-20261009/summary.json`. These are load controls; rejected
writes were never executed. The canonical pin has no GS section-base
KOperation. The prototype control fails before a typed-base program can be
loaded, so **typed-base read/write admission and execution remain unproved**.
This rules out a direct DATASEC-pointee contract, not every possible stock
contract over the unchanged areas. The compiler's per-variable instance
arrays and CPU-argument replacement are retired; GS sites stay unresolved
until the original-area producer and writable field view are admitted.

The standard kfunc return contracts do not resolve the remaining address
obligation: a scalar return remains scalar, an ordinary `void *` remains scalar, a
record pointer becomes `PTR_TO_BTF_ID`, and `rdwr_buf_size` describes bounded
memory starting **at the returned address** (`check_kfunc_args` and
`check_kfunc_call` in `kernel/kernel/bpf/verifier.c`). The GS-loaded delta is
not that address. Labeling it as the live section's pointer would give stock
verification incorrect bounds; accepting a same-layout record BTF alone
would not establish the producer either. The open problem is a sound stock
contract for the actual delta/origin relation, CPU context and writable
source fields, followed by the requested real typed-base read/write control.

## Historical evidence (superseded representations)

The sections below record earlier scoped pilots and their limits. Their
private instance representations are not the end-state rule or rollout.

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
