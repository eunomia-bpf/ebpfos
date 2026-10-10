# Substring parsing changed unsigned BTF enums into signed values

A textual type parser can change a callable contract even when it finds the right type name and width. In particular, testing whether the text contains SIGNED also matches UNSIGNED.

## What happened

The 2026-10-05 [I record, C++ compiler port](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) compares all 1,013 BTF-backed rows: 985 signature spellings matched the retired parser; 28 corrected unsigned enums that its `'SIGNED' in attrs` test had treated as signed. The C++ path read binary BTF with libbpf and used native Clang declarations to preserve the actual enum ABI. Eighteen absent BTF function records remained explicit failures. The 991 valid entries out of 1,031 were entry-IR results, not BPF emission or admission. Raw: `results/i-route-compiler-20261005/{comparison.json,native-declarations.json,host-tests.log}`.

## Root cause

The source report identifies the substring bug. Inference: a printable description had become a second, incomplete implementation of BTF's structured encoding rules.

## Options and trade-offs

Token-aware text parsing could repair this one ambiguity with little effort, but would retain a duplicate type model and product-path Python. Binary BTF APIs and the native frontend require a C++ integration but preserve signedness, widths and ABI behavior and fit [Design Compilation and P2/P4](../design.md). This has compiler cost; it establishes no runtime speedup and does not bypass any stock verifier restriction.

## Decision and rule location

The native compiler port corrected the 28 spellings. Its native-entry consumer was later retired; the durable rule is [Design Compilation](../design.md): LLVM passes and libbpf's C API, with source semantics preserved. Do not restore the old parser to reproduce its wrong output.

## Notice it early

Compare signed and unsigned enums with the same width and values above the signed range. Inspect binary BTF and the frontend's actual ABI rather than accepting agreement with a historical text report.

## Related lessons

[Debug type recovery](debug-type-recovery.md), [product generators](product-generators.md), [scalar entry extension](scalar-entry-extension.md).
