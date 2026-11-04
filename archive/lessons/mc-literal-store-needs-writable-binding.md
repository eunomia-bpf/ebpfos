# A store cannot target a materialized immutable literal

Recovering an ELF literal's address for reading does not authorize source
stores through that address. A private immutable copy cannot stand in for
the original writable object and its observable updates.

## What happened

On 2026-10-10, [b26af530](https://github.com/eunomia-bpf/ebpfos/commit/b26af53002146d64fa52e0dd14495e1f92d71c8d)
added a host control that stores through a RIP-relative `.literal` address.
The old lifter accepted it; the repaired rule refuses the store with a typed
data-binding diagnostic. [Analysis](../../experiments/p-asm-files/BATCH.md),
[CSV](../../experiments/p-asm-files/constant-sections-20261010.csv) and the
[complete fixture patch](https://github.com/eunomia-bpf/ebpfos/commit/b26af53002146d64fa52e0dd14495e1f92d71c8d)
retain this negative and the successful read family in
`results/p-linked-constants-20261010.tar.gz`. No invalid store was executed;
1,024 separate native/BPF pairs cover the supported read family instead.

## Root cause

The address helper materialized one immutable LLVM object per ELF section but
did not reject store instructions. Inference: using that object for a source
write would lose the real object's identity/effects and violate the immutable
IR contract. Host acceptance alone does not demonstrate an executed miscompile.

## Options and trade-offs

Making the private copy mutable avoids the IR contradiction but still does
not establish shared source storage, write authority or observation by other
functions. Refusing stores is a small generic change that preserves Linux
semantics while leaving a compilation barrier. A typed writable binding needs
actual source object and field contracts, more effort and ordinary stock
checks. No runtime cost is measured. [Design's one-memory and field-authority
requirements](../design.md) favor that real binding over a copied substitute.

## Decision and rule location

`FunctionEmitter::readOnlyAddress` checks the MC opcode's `mayStore` flag in
[asm_function_lifter.h](../../tools/componentizer/plan/asm_function_lifter.h).
Writable access remains an explicit typed-data obligation under [design](../../docs/design.md).

## Notice it early

Pair each recovered literal load with a store using the same address. Inspect
the emitted object's mutability and whether the actual source storage and
updates survive, rather than treating a valid address as write permission.

## Related lessons

[Writable rodata](elf-rodata-name-is-not-immutability.md),
[complete literal spans](mc-literal-needs-complete-access-span.md),
[source write authority](source-census-authority.md).
