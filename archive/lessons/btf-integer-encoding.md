# Substring parsing changed unsigned BTF enums into signed values

A textual type parser can change a callable contract even when it finds the right type name and width. In particular, testing whether the text contains SIGNED also matches UNSIGNED.

## What happened

The 2026-10-05 [I record, C++ compiler port](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) compares all 1,013 BTF-backed rows: 985 signature spellings matched the retired parser; 28 corrected unsigned enums that its `'SIGNED' in attrs` test had treated as signed. The C++ path read binary BTF with libbpf and used native Clang declarations to preserve the actual enum ABI. Eighteen absent BTF function records remained explicit failures. The 991 valid entries out of 1,031 were entry-IR results, not BPF emission or admission. Raw: `results/i-route-compiler-20261005/{comparison.json,native-declarations.json,host-tests.log}`.

The revised [October 5 C++ port recovery](../history/data/i-route-compiler-20261005.tar.gz.md) retains signature descriptions separately from complete backend outcomes. The [direct-entry report](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/COMPILER-PORT.md) preserves native arguments, result, calling convention and extension attributes; its 991 surviving entry descriptions do not mean 991 emitted BPF objects. The completed [typed-fault compile](../history/data/i-route-compiler-20261005.tar.gz.typed-fault-outcomes.csv) has one emitted object, 42 entry failures, two lowering failures and 986 codegen failures; [entry-preserving lowering](../history/data/i-route-compiler-20261005.tar.gz.entry-preserved-outcomes.csv) moves only those two failures to codegen and still emits one. Neither has configured guest admission or composed execution. The [scope rows](../history/data/i-route-compiler-20261005.tar.gz.measured-scope.csv) preserve those null measurements. Correct enum signedness and a native frontend remove a duplicate textual ABI model at compiler integration effort, while stack arguments, aggregate results, real pointer contracts and compatible typed calls still need complete lowering and unchanged-stock checks. The historical scalar context/u32-result slot cannot invoke arbitrary native signatures by casting. Its retirement leaves today's [Design Compilation and typed exports](../../docs/design.md), with no measured runtime benefit from this host type repair.

## Root cause

The source report identifies the substring bug. Inference: a printable description had become a second, incomplete implementation of BTF's structured encoding rules.

## Options and trade-offs

Token-aware text parsing could repair this one ambiguity with little effort, but would retain a duplicate type model and product-path Python. Binary BTF APIs and the native frontend require a C++ integration but preserve signedness, widths and ABI behavior and fit [Design Compilation and P2/P4](../../docs/design.md). This has compiler cost; it establishes no runtime speedup and does not bypass any stock verifier restriction.

## Decision and rule location

The native compiler port corrected the 28 spellings. Its native-entry consumer was later retired; the durable rule is [Design Compilation](../../docs/design.md): LLVM passes and libbpf's C API, with source semantics preserved. Do not restore the old parser to reproduce its wrong output.

## Notice it early

Compare signed and unsigned enums with the same width and values above the signed range. Inspect binary BTF and the frontend's actual ABI rather than accepting agreement with a historical text report.

## Related lessons

[Debug type recovery](debug-type-recovery.md), [product generators](product-generators.md), [scalar entry extension](scalar-entry-extension.md).

## C boolean object versus LLVM register width, 2026-10-13

The [native-call preparation repair/CSV](../../experiments/p-asm-files/native-call-declarations-20261013.md)
finds `__preempt_count_dec_and_test` aborting canonical preparation after bulk
registration: source debug/BTF `_Bool` objects are eight bits, LLVM returns `i1`.
Accept that representation only with both boolean encodings and a one-byte BTF
result. Source identity and complete graph equality still refuse the canonical
inlined variants; five host controls retain that distinction. Raw initial
abort and paired checks: `results/p-native-call-declarations-20261013/`.
