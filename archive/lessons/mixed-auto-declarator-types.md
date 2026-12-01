# One auto declaration tried to deduce two LLVM pointer types

A shared `auto` declaration requires consistent deduction across its declarators. Grouping an LLVM integer-type pointer and pointer-type pointer into one declaration prevented the source-span control from compiling; compatible conceptual roles do not make their C++ deduced types identical.

## What happened

On 2026-10-10, the first descriptor-span control build reported `auto` deduced as `IntegerType` for `word` and `PointerType` for `pointer` at `auto *word=builder.getInt64Ty(),*pointer=builder.getPtrTy();`. Raw `results/sc-descriptor-write-effects-20261010.tar.gz: object-control-build-first.log` retains this error alongside the separate unavailable ElementType method. [2a267a67](https://github.com/eunomia-bpf/ebpfos/commit/2a267a6783395ab6723d92bdd43203af08ff0cf7) uses separate declarations; the corrected build and four source-span cases pass. [Analysis and CSV](../archive/experiments/sc-static-calls/descriptor-write-effects.md), [corrected C++ control](../../tools/componentizer/static_calls/test_object_types.cpp).

## Root cause

The authored control grouped two distinct LLVM return types under one placeholder deduction. The compiler diagnostic supports that preparation failure; it supplies no native instruction failure, bad BPF object or verifier rejection.

## Options and trade-offs

Separate `auto` declarations preserve each precise type at negligible source effort. Explicitly naming each LLVM class is also correct but adds verbosity and API coupling. Converting both to a common base solely to keep one declaration can lose useful type information and requires checking subsequent uses. The chosen split preserves the control's Linux operand model under [Design P2/P4](../../docs/design.md), adds no runtime work and changes no stock check. There is no measured performance or admission benefit from this build repair.

## Decision and rule location

The separate declarations live in [test_object_types.cpp](../../tools/componentizer/static_calls/test_object_types.cpp). [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful host-build versus guest-result reporting. No new repository gate or verifier rule is needed.

## Notice it early

Compile controls against the actual LLVM headers before drawing conclusions. When one declaration groups builders returning different subclasses, inspect each deduced type and keep the failed log before retrying.

## Related lessons

[ElementType construction](llvm-elementtype-attribute-construction.md), [materializer lookup](materializer-method-hid-body-helper.md), [descriptor destination spans](descriptor-store-complete-destination-span.md).
