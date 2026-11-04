# Narrowed alignment arithmetic was mistaken for pointer reconstruction

An integer derived from a pointer can be a numeric displacement rather than a reconstructed pointer. Rejecting every narrowing conversion in that flow obscured `memchr_inv`'s original read graph: its input still supplied the pointer base, while truncated alignment arithmetic supplied only the GEP index. Permitting narrowing without checking that distinction would instead grant pointer authority to unrelated integers. [Scoped analysis](../../experiments/v-verifier/NARROWED-OFFSETS-20261010.md).

## What happened

On 2026-10-10 [9a5feb6b](https://github.com/eunomia-bpf/ebpfos/commit/9a5feb6b2fb8057fe00cfadc4cb3ce8ef370ecd9) retained `ptrtoint`, `trunc i32`, alignment arithmetic and `zext` when their terminal use was a GEP index with an independently supplied base. Existing scalar-tail arguments and checked readers carry the result; no cast, source read or logical linking type is discarded. Null and reconstructed bases, source writes, atomic reads and unknown forwarding remain excluded. [Report](../../experiments/v-verifier/NARROWED-OFFSETS-20261010.md), [CSV](../../experiments/v-verifier/NARROWED-OFFSETS-20261010.csv).

The final LLVM 18.1.3 generic control matches 4,096 separate native/eBPF KVM pairs over six output words and seventeen returns; five named globals admit with 189 processed instructions. Native execution uses canonical `2d3e88d9f`, eBPF image #108 `48cdc9785170`, with stock limits unchanged. Baseline `memchr_inv` rejects its UNKNOWN prototype at six processed instructions; the changed body passes that barrier and stops at 1,000,001 instructions. These Linux loads execute no entry and establish no original-function admission gain. An earlier observer subtracting a map pointer from an opaque result rejected after native execution; its BPF arm executed zero cases. Raw `results/v-numeric-displacement-20261010.tar.gz` retains all attempts and compiler hashes. [Exact outcomes](../../experiments/v-verifier/NARROWED-OFFSETS-20261010.csv).

The negative null-base control needed literal LLVM IR: Clang 18 transformed its C spelling into a full-width mask/inttoptr case, exercising an existing exclusion. The final host checks include narrowed indices, loaded indices without repacking their records, null/reconstructed bases, module order, extraction, changed-body rechecks and idempotence. [Source/tests](https://github.com/eunomia-bpf/ebpfos/commit/9a5feb6b2fb8057fe00cfadc4cb3ce8ef370ecd9).

## Root cause

The patch distinguishes a numeric terminal from reconstructing an address. Inference: rejecting narrowing by representation alone conflated the index's integer semantics with the independently retained base's pointer authority. A separate pass-order defect checked the read graph after compiler-generated argument stores had appeared; that is recorded in [wrapper-induced opacity](compiler-wrapper-induced-pointer-analysis-opacity.md). [Report and retained checks](../../experiments/v-verifier/NARROWED-OFFSETS-20261010.md).

## Options and trade-offs

Keeping every narrowed flow opaque is conservative but blocks an original Linux read that the current scalar ABI can express. Treating arbitrary truncated words as pointers is simpler and loses source bits, origin and stock safety. Following the actual terminal use and retaining the independent base costs compiler analysis and negative controls, while preserving Linux's arithmetic and the verifier's bounds/lifetime obligations. Widening the source arithmetic or removing casts to improve acceptance would change its semantics. The chosen C++ LLVM rule fits [Design P2–P4/P9](../../docs/design.md); it reuses existing argument storage rather than adding a compatibility runtime. No speed was measured, no verifier budget was raised, and removing one prototype failure still leaves the stock instruction limit. [Implementation and exclusions](https://github.com/eunomia-bpf/ebpfos/commit/9a5feb6b2fb8057fe00cfadc4cb3ce8ef370ecd9).

## Decision and rule location

The numeric-terminal classification lives in [numeric_address_uses.h](../../tools/componentizer/idioms/numeric_address_uses.h), with original read-graph handling in [address_value_arguments.h](../../tools/componentizer/idioms/address_value_arguments.h). [Design Verification](../../docs/design.md) owns static admission and [pointer identities](../history/idioms/pointer-identities.md) describe the separate origin obligation. The published report leaves WK attribution pending and prioritizes the actual AVX map-bounds regression. It grants no completed Linux closure. [Scoped outcomes](../../experiments/v-verifier/NARROWED-OFFSETS-20261010.md).

## Notice it early

Trace which operand supplies the GEP base and which supplies the index, preserving widths and casts. Pair the valid independent-base case with null/reconstructed bases and genuine loaded pointers. Inspect emitted IR before assuming a C negative fixture retains its intended operation. Record a prototype repair and a later budget stop as different outcomes. [Retained host/KVM checks](../../experiments/v-verifier/NARROWED-OFFSETS-20261010.csv).

## Related lessons

[Loaded numeric offsets](loaded-offset-versus-pointer-value.md), [integer-field address observations](integer-field-address-bits-versus-pointer-authority.md), [wrapper-induced opacity](compiler-wrapper-induced-pointer-analysis-opacity.md), [IR function identity](ir-function-order-reporting.md), [partial stock scope](partial-stock-cohort-scope.md).
