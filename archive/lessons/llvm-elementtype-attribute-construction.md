# A control used an unavailable ElementType constructor

A source-span control must express the indirect assembly operand's actual element type through the installed LLVM API. An assumed convenience constructor that LLVM 18 does not provide prevented this host control from building, before it could test the descriptor analysis.

## What happened

On 2026-10-10, [2a267a67](https://github.com/eunomia-bpf/ebpfos/commit/2a267a6783395ab6723d92bdd43203af08ff0cf7) published the descriptor-store controls. Their first build attempted `Attribute::getWithElementType`; LLVM 18 has no such member. The corrected source uses `Attribute::get(context, Attribute::ElementType, type)` for the indirect asm parameter. Raw `results/sc-descriptor-write-effects-20261010.tar.gz: object-control-build-first.log` retains the failure; the corrected build and four source-span cases pass. The original CPU-effect lesson retained this diagnostic before its separation here. [Analysis and key CSV](../archive/experiments/sc-static-calls/descriptor-write-effects.md), [actual control](../../tools/componentizer/static_calls/test_object_types.cpp).

The same run separately retains an initially misresolved LLVM include path in the baseline snapshot. Neither preparation error supplies a verifier rejection, KVM execution or failed native descriptor operation. [Recorded build scope](../archive/experiments/sc-static-calls/descriptor-write-effects.md).

## Root cause

The authored control assumed an API spelling rather than constructing the typed attribute through the actual LLVM 18 interface. The corrected source and failed compiler log support that explanation; no runtime error is inferred from the unusable host build.

## Options and trade-offs

Using the installed typed-attribute constructor is small control effort and preserves the actual source operand contract. Dropping ElementType might get past this spelling error but would remove the property the indirect-asm control needs. Changing toolchain versions solely for a presumed convenience method adds build/compatibility effort without evidence of benefit. This host repair preserves the compiler's Linux contract under [Design P2/P4](../../docs/design.md), changes no stock checking and has no measured runtime or admission gain.

## Decision and rule location

The actual construction lives in [test_object_types.cpp](../../tools/componentizer/static_calls/test_object_types.cpp). [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest preparation versus execution claims. No new product gate or verifier rule follows.

## Notice it early

Compile the focused control against the actual LLVM headers before interpreting its results. Preserve the compiler diagnostic and confirm the corrected operand still carries its required element type; a successful build without that contract would test another subject.

## Related lessons

[Descriptor destination spans](descriptor-store-complete-destination-span.md), [mixed auto declarations](mixed-auto-declarator-types.md), [materializer lookup](materializer-method-hid-body-helper.md), [C++ libbpf initialization](libbpf-options-cxx-initialization.md).
