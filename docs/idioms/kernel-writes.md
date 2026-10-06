# Kernel field and global writes

Status: end-state design; previous substitution experiments are historical,
not closure proofs. [Architecture](../design.md).

## Authority and representation

A verified constructor/export or typed hardware entry establishes a live
pointer with its layout, bounds and lifetime. A recovered layout or integer
address establishes no write authority. A function's authority is the exact
field set its source writes, computed from IR; linking and type versions
keep those layouts consistent. Component grouping does not manufacture
additional rights.

The stock verifier still checks pointer kind, bounds, width and lifetime.
Readonly, untrusted and nullable pointers cannot be upgraded by field
declarations. A scalar-field contract cannot authorize pointer publication
or reference transfer. Any program-type field-access interface must preserve
those checks and the original type/width semantics; it is not permission to
invent a new verifier analysis. A supported writable object representation
for arbitrary shared Linux layouts remains an explicit design obligation.

## Compiler and runtime

C++ LLVM passes preserve original loads/stores, addresses, widths,
volatile/atomic behavior and control flow. Derive write sets from actual
source operations and retain source synchronization; do not introduce staged
writeback or copied object representations. Source members may verify in
their checked eBPF caller context when global verification loses required
pointer facts.

Compiled constructors and lifetime exports supply the objects. The runtime
links version-compatible code and performs source-equal epoch migration;
all functions accessing a changed layout switch together. Hardware atomics
use KOperations when necessary. Permission acquires neither a lock nor an
owned reference.

Globals stay in the one shared representation and are initialized by
compiled exports. Scalar/array buffers need bounded write authority rooted
in that particular allocation, not an arbitrary integer address. Per-CPU
writes additionally require genuine instance selection and CPU stability;
preserve IRQ/preemption state and atomicity. Read-only selection grants no
write permission.

## Soundness and limits

Each write targets exactly the source field, with the same ordering and
synchronization. A field-set declaration must not widen an access or allow
unrelated memory. Pointer publication, bitfield read-modify-write, allocation,
RCU protection and concurrent mutation are separate contracts. Version
migration cannot leave readers compiled against retired layouts.

## Closure pilots

`bprm_stack_limits` and `vm_stat_account` are candidates for small scalar-field
closures. The former writes `linux_binprm.argmin`; the latter updates MM
accounting fields. Construct valid objects in an eBPF driver through exports
where available. Admit all members and compare fields/returns on identical
inputs with the native source closure run separately in four-vCPU KVM.
Absent/wrong-width authority diagnostics complement, but do not replace,
complete-function tests. No end-state closure proof is claimed here.
Historical evidence: [history](../history/2026-10-06-effect-idiom-transitional-notes.md).
