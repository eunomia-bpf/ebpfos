# Per-CPU pointers

## Verifier-native form

Import a native per-CPU VAR as an extern `.ksyms` object, retaining the
source per-CPU storage convention and exact-image BTF. Libbpf relocation and
the stock verifier establish `PTR_TO_BTF_ID | MEM_PERCPU`; an ordinary
integer address or `bpf_rdonly_cast` cannot manufacture this flag.

For current-CPU addressing emit `bpf_this_cpu_ptr` (helper 154). For an
explicit CPU emit `bpf_per_cpu_ptr` (153), retaining its nullable result and
source CPU-validity conditions. These helpers remove the per-CPU flag for
one CPU instance and return readonly memory or a BTF pointer with the native
storage size/type. A pointer-valued VAR is a *slot*: load the slot before
using its pointee. Do not mistake its address for the loaded object.

The existing C++ [GS operand lowering](../../tools/componentizer/plan/asm_lifter.h)
and [native per-CPU storage analysis](../../tools/componentizer/btf_storage_types.h)
implement the named-global current-CPU subset. The helper arguments and
return kinds are defined in [kernel helpers](../../kernel/kernel/bpf/helpers.c);
`MEM_PERCPU` prohibits direct access before CPU-instance selection in the
[stock verifier](../../kernel/kernel/bpf/verifier.c).

## Compiler and L1

LLVM retains section/BTF provenance, lifts GS operands through LLVM MC,
emits the CPU-selection helper and exact field accesses, and preserves the
source integer/pointer storage distinction. Dynamic per-CPU pointers must
already have verifier-recognized provenance; no numeric address fallback is
a replacement. Explicit CPU indices, offsets, size and nullability remain
visible to the verifier.

L1 executes a non-sleeping component on the selected CPU through its entry
and epoch lease. It must preserve the native caller's interrupt/preemption
context used by context-sensitive operations. Migration prevention is
necessary across CPU selection and access. Source operations requiring
interrupt exclusion or atomic this-CPU updates need U's matching effect
contract; migration prevention alone is insufficient. Added entry bookkeeping
must not change the value of a source preemption-state query.

## Soundness and limits

The relocated VAR denotes the same native per-CPU allocation. CPU selection
returns the same instance as the source GS/per-CPU operation; typed field
access has the same native offset and width. This argument assumes the
source execution context and helper/access stay on that CPU. No copying or
snapshot of the whole per-CPU object is introduced.

The implemented pilot subset is named-global current-CPU **reads**. Stores,
atomic operations, mutable returned pointers, CPU migration across steps,
unknown explicit CPU indices and arbitrary scalarized per-CPU pointers are
not covered by these pilots. Readonly helper results do not authorize native
writes. An added null return for an invalid CPU cannot silently replace a
source operation whose contract required a valid CPU.

## Real pilots

`irq_fpu_usable` reads per-CPU preemption/FPU state; `rcu_is_cpu_rrupt_from_idle`
reads per-CPU context-tracking counters. Both belong to the current cohort.
The latter's name does not make it an RCU-pointer pilot: its relevant idiom
is current-CPU storage. A completed pilot must show helper 154 in each
emitted object, stock admission, native replacement calls and identical
BusyBox output in four-vCPU KVM. Results: [pilot status](README.md).

## Completed pilot evidence

On the isolated matching-source **2d3e88d9f** runtime variant, both freshly
compiled bodies are stock admitted, published, bound and exercised in
four-vCPU KVM. `irq_fpu_usable` receives **1** compiled call;
`rcu_is_cpu_rrupt_from_idle` receives **48**; **zero fallbacks**, native-equal
BusyBox output and first divergence **−1**. Emitted helper-154 counts are
**3** and **2**, respectively. The source-valid current-CPU read subset
passes these pilots; CPU-indexed reads, writes and atomic updates remain
unproven. [Full report and limits](../../experiments/v-verifier/TYPE-IDIOM-PILOTS.md).
