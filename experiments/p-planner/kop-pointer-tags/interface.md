# Typed pointer and flag halves

The `AND64ri8` descriptor accepts an **already separate pair**: an input pointer
and scalar flags. It returns that exact pointer and writes `flags & mask` to a
checked eight-byte output. Masks 1, 3 and 7 are generated from LLVM MC's concrete
operand encodings. The BTF name is `bpf_ebpfos_kop_ptr_tag_parts`; the payload is
`(BTF function ID << 8) | mask`. Its four vanilla BPF instructions retain the
input pointer's verifier state, including type, bounds, offset, references and
trust. Scalar input remains scalar. No cast or new verifier rule is involved.

The native ABI is `(RDI pointer, RSI flags, RDX output) -> RAX pointer`;
RCX is the scalar scratch register. Its MC sequence moves the pointer unchanged,
masks the scalar half and stores that half. It implements the pair
representation, and does not perform an AND on a raw pointer register.

P may use this primitive when lifting a tag operation whose pair representation
has already been established. An aligned pointer round-trip in SSA can keep its
pointer half instead of combining the halves into an integer; the compiler must
prove that the original pointer has no bits in the tag mask. Do not infer this
from a pointer cast or the alignment of the word containing a pointer.

An encoded word loaded from kernel memory has no separate pointer half. It
needs a storage contract establishing the type, representation and lifetime of
all writers before this descriptor can apply. Returning a trusted pointer from
that scalar would fabricate authority. `bpf_rdonly_cast` would give an untrusted
result with fault-tolerant reads; it does not supply the requested static proof
for mutable kernel state. Those source rows remain unresolved. In particular,
this primitive alone does not lower mutex/rwsem owner words or xarray entries.

The measured rank and execution evidence are recorded in `STATUS.md`; candidate
mask counts are not admissions or proof of a tagged representation.

## Current-task address uses

P's `current_task` and `kop_current_task` lowerings now keep two representations
when the source has both pointer and numeric uses. The typed current-task
helper or KOperation serves pointer uses. Direct 64-bit bitwise operations,
shifts, multiplication, division and remainder use stock
`bpf_get_current_task` (helper 35), which returns the same address as a scalar.
Ordinary ADD/SUB offsets retain the typed value. If only numeric uses remain,
the typed read is omitted.

This rule applies after P has identified a current-task read with the
`current_task` global operand. Other globals are unchanged. It preserves a
typed pointer alongside source tag calculations without converting a scalar
back into a trusted pointer. A later dereference of a calculated scalar still
needs its own static pointer proof. This does not recover a pointer from a
tagged word loaded from memory, or establish a writer/lifetime contract.

The source change and four-vCPU fixture are described in
[task-address/README.md](../../../archive/experiments/p-planner/kop-pointer-tags/task-address/README.md). The fixture checks both the
helper fallback and bound MC-generated current-task read, including a typed
PID access alongside numeric OR uses. It measures bounded executions; it does
not establish source admission or composed BusyBox execution.
