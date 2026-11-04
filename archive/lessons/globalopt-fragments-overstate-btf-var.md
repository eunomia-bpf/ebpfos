# GlobalOpt fragments can overstate BTF variable storage

Splitting a source record into scalar globals can leave debug metadata that
describes each new allocation as the entire old record. Optional BTF fallback
can then make a successful load appear to establish independent global
checking when it has lost the required type information.
[2026-10-10 repair](https://github.com/eunomia-bpf/ebpfos/commit/f14d6d57b02c17c98b7d0149a946b748c0c817a6).

## What happened

GlobalOpt splits a C record into scalar globals while keeping debug expressions
that identify fragments of the original record. LLVM 18's BTF emitter describes
each VAR with that original record type, ignoring the fragment. The ELF storage
and BTF DATASEC then disagree.

On 2026-10-10, WK's `copy_cpu_funcs` object loaded with zero independently checked
globals. Libbpf had discarded invalid optional BTF. A scoped canonical-stock KVM
load captured the original BTF log before the program log overwrote it:
`pstate_funcs` was 72 bytes, but each split variable occupied 8 bytes;
DATASEC validation rejected `Invalid size`. The object loader had already
resolved DATASEC sizes and offsets, so this was the actual relocated type/storage
mismatch, rather than an unrelocated metadata diagnostic.

The ABI pass now selects a complete source field at the exact fragment offset,
checks its scalar storage type and size, and emits a whole-variable description.
It retains the source binding separately. Padding, overlapping unions, bitfields
and partial fragments remain unresolved; pointers retain their original types.
This repairs metadata without altering memory operations or verifier semantics.
The repair is [f14d6d57b](https://github.com/eunomia-bpf/ebpfos/commit/f14d6d57b02c17c98b7d0149a946b748c0c817a6).

[Analysis and CSV](../../experiments/v-verifier/GLOBAL-FRAGMENT-BTF-20261010.md)
retain the named stock success, unchanged instructions/relocations, six exact
field controls, five exclusions, and 4,096 separate native/eBPF KVM pairs with
zero differences. Whole-image acceptance remains WK's next containing run.
Raw: `results/v-result-projections-20261010.tar.gz` (`stock/btf-load.log`,
`stock-fixed/`, `generic-stock/`, `differential-final/`).

## Root cause

The fragment expression described the source binding, but the BTF variable
type still described the complete source record. The relocated DATASEC's
8-byte allocations could not contain that 72-byte type. Libbpf's optional
BTF fallback hid this separate failure behind a successful program load.
[Original and corrected BTF observations](../../experiments/v-verifier/GLOBAL-FRAGMENT-BTF-20261010.csv).

## Options and trade-offs

- Drop BTF: small effort and preserves the recorded caller-context load, but
  loses independent global prototype checking. It does not meet the
  [design's typed linking and verification obligations](../../docs/design.md).
- Guess a scalar type from allocated storage: simple, but loses the Linux
  field's signedness, code/data pointer distinction and other source contracts.
- Project a complete source field at its exact fragment offset: the chosen
  C++ repair shares the parameter projection's field walk and preserves
  source bindings separately. Conservative exclusions leave ambiguous or
  partial storage unresolved. Metadata work costs compiler effort, while
  the measured unchanged instructions establish no new execution cost;
  no timing or whole-image acceptance result is inferred. Stock type checks
  and budgets remain intact.

## Decision and rule location

The rule is in [global_fragment_debug.h](../../tools/componentizer/component_link/global_fragment_debug.h),
using the same exact-field walk as parameter projection. Read the BTF log before
crediting a load as independent global admission.
The [source-field walk](../../tools/componentizer/component_link/source_fragment_type.h)
retains the source type; the [design](../../docs/design.md) owns typed linking and
faithful compilation. The representative execution uses a separate native
oracle and does not execute `copy_cpu_funcs`.

## Notice it early

Compare BTF VAR types with relocated DATASEC allocation sizes, capture the
BTF failure before a shared log is overwritten, and require the named global
success before reporting independent admission. Inspect executable sections
and relocations separately from debug metadata, as in the
[retained controls](../../experiments/v-verifier/GLOBAL-FRAGMENT-BTF-20261010.md).

## Related lessons

- [Optional BTF fallback](px2-optional-program-btf.md).
- [Native register fragments](native-record-padding-and-debug-slices.md).
- [Diagnostic buffers have different producers](px2-verifier-log-capacity.md).
