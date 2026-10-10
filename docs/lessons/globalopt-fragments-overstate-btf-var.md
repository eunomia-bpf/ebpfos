# GlobalOpt fragments can overstate BTF variable storage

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
Dropping BTF would preserve the old caller-context load but lose the global
prototype check. Guessing a scalar from storage alone would erase source types.

[Analysis and CSV](../../experiments/v-verifier/GLOBAL-FRAGMENT-BTF-20261010.md)
retain the named stock success, unchanged instructions/relocations, six exact
field controls, five exclusions, and 4,096 separate native/eBPF KVM pairs with
zero differences. Whole-image acceptance remains WK's next containing run.
Raw: `results/v-result-projections-20261010.tar.gz` (`stock/btf-load.log`,
`stock-fixed/`, `generic-stock/`, `differential-final/`).

Rule: [global_fragment_debug.h](../../tools/componentizer/component_link/global_fragment_debug.h),
using the same exact-field walk as parameter projection. Read the BTF log before
crediting a load as independent global admission.
Related: [optional BTF fallback](px2-optional-program-btf.md),
[native register fragments](native-record-padding-and-debug-slices.md).
