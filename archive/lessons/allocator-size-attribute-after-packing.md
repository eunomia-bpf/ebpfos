# Argument packing changed the parameters named by alloc_size

An allocator's optimization attribute names physical integer parameters. Packing and reordering the call arguments can leave that attribute naming a pointer or a different value even when the source size value is transported correctly. Excluding every attributed allocator avoids the mismatch but leaves real kernel callers uncompiled. [Allocation ABI result](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md).

## What happened

On 2026-10-10 [ab5f03a2](https://github.com/eunomia-bpf/ebpfos/commit/ab5f03a211d4eda79aafee452e81ccf7b6faa658) removed the scalar packer's blanket `alloc_size` exclusion. The real vmalloc declaration's source size argument 0 becomes physical argument 1. The C++ pass remaps each retained size/count factor on definitions and calls, dropping the attribute if either factor moves into the scalar buffer. [Actual pass repair](https://github.com/eunomia-bpf/ebpfos/blob/ab5f03a211d4eda79aafee452e81ccf7b6faa658/tools/componentizer/idioms/scalar_arg_packets.cpp).

The [CSV](../../experiments/v-verifier/ALLOCATION-ABI-20261010.csv) retains three allocator-attribute host cases within 1,105 record/value/effect comparisons and two selected Linux callers. Both callers lose the nine-argument call failure after lowering to five arguments, but fail the required assembly check; one backend diagnostic also aborts on opcode 22. Five WK rows are candidates, not five compiled functions. A separate generic fixture matches 4,096 native/eBPF KVM pairs across six output words, with three named bodies independently checked at 227 processed instructions. That comparison proves neither real heap behavior nor these Linux callers' admission. Raw `results/v-allocation-abi-20261010.tar.gz`; [scopes and identities](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md).

## Root cause

Source parameter numbering was carried across a changed physical prototype. The attribute cannot name a value stored inside a packet as though it were still a register parameter. The original exclusion also prevented testing the allocator ABI at all. [Remapping and eligibility changes](https://github.com/eunomia-bpf/ebpfos/commit/ab5f03a211d4eda79aafee452e81ccf7b6faa658).

## Options and trade-offs

Keeping the exclusion is cheap and conservative but leaves the source call blocked. Copying old indices costs little and can assert the wrong allocation relation. Removing every size hint preserves defined call behavior but loses useful optimization information. Remapping representable factors and dropping only unrepresentable hints preserves exact source values and valid attributes with modest C++ work. A richer optimization relation for packet fields would require additional analysis; inventing an allocation size or native helper would change the source contract or violate the end-state design. No runtime cost or heap-performance gain was measured; ordinary stock checks still apply. [Chosen implementation and controls](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md), [Design Compilation/P4/P6](../../docs/design.md).

## Decision and rule location

The compiler's `packedAttributes` owns the physical remapping; [Design Compilation](../../docs/design.md) owns faithful C++ ABI lowering and logical linking types. The scoped repair is implemented, but the two real callers remain blocked and WK's next image delta is required. [Current result](../../experiments/v-verifier/ALLOCATION-ABI-20261010.md).

## Notice it early

After changing a prototype, inspect attributes that refer to parameter indices on both declarations and call sites. Test one retained factor, two retained factors and a factor moved into storage; compare source value/effects separately from LLVM structural checks, backend output and admission. [Three recorded attribute controls](../../experiments/v-verifier/ALLOCATION-ABI-20261010.csv).

Do not infer the same failure for ordinary parameter attributes. The
[October 12 REP contract host diagnostic](../../experiments/p-asm-files/nonnull-contracts-20261012.md)
removes an encoding operand and a forwarded pointer result through
`projectRegisterResults`: LLVM 18's `CloneFunctionInto` remaps the retained
pointer from argument one to zero with `nonnull` and `dereferenceable(1)`
intact, and module verification passes. This differs from function attributes
that encode physical parameter indices. Raw `results/p-nonnull-contracts-20261012.tar.gz`
retains the diagnostic source and output; this is structural evidence, not
a KVM execution or whole-image inference result.

## Related lessons

[BPF call ABI](bpf-call-abi.md), [scalar argument lifetimes](scalar-argument-packet-lifetimes.md), [logical versus physical signatures](signature-btf-records.md), [pointer-return scope](pointer-return-globals.md).


The [October19 unused-pointer ABI family/CSVs](../../experiments/p-asm-files/entry-argument-layout-20261019/analysis.md) exercises an intentionally erased pointer-to-pointer formal as i64. Its host control generator sets function attributes before CloneFunctionInto,butcloning copies the old parameter attributes afterward:LLVM rejects nocapture on i64. Clear only that intentionally erased test formal's pointer attributes after cloning,andpreserve the other formals/function attributes. The failed module is not executed;20 final paired audit controls and24,576 KVM native/scalar register-ABI pairs pass. This is a control-generator repair,not permission to discard attributes from a used production pointer.
