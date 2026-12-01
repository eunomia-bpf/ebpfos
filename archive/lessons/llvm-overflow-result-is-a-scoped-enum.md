# LLVM's overflow result is a scoped enum

Compiler analysis code must use the installed LLVM API exactly. A misspelled
enum qualification can prevent the intended source-range rule from building;
it says nothing about Linux semantics or stock verification.

## What happened

On 2026-10-10, [5c5360bb](https://github.com/eunomia-bpf/ebpfos/commit/5c5360bb)
retained the failed build and minimal controls in the
[allocated-tail analysis and CSV](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).
The first LLVM 18 build used `ConstantRange::NeverOverflows` and failed:
the enumerator belongs to `ConstantRange::OverflowResult`. The corrected
qualification builds. Two minimal syntax controls retain failure/success
verdicts independently of the product build.

[Analysis and CSV](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).
Raw: `results/sc-allocated-tails-20261010.tar.gz`
(`overflow-enum-invalid.cpp`, `overflow-enum-invalid.log`,
`overflow-enum-valid.cpp`, `toolchain-checks.json`). No execution claim.

## Root cause

`NeverOverflows` is declared in `ConstantRange::OverflowResult`, a scoped enum,
not directly in `ConstantRange`. The invalid and valid syntax controls isolate
that API error from the larger compiler build. [Retained controls](../archive/experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).

## Options and trade-offs

Qualifying the installed enumerator fixes compilation without changing the
range condition or generated Linux code. Guessing another numeric value or
dropping the overflow check would be little work but could falsely supply
allocation capacity. Using a separate overflow implementation adds effort and
duplicated arithmetic semantics with no measured benefit. The chosen API fix
fits [design Compilation/Verification](../../docs/design.md); no verifier admission or
performance improvement is claimed by the syntax controls.

## Decision and rule location

The source range implementation uses the declaring LLVM header's API in
[indirect_calls.h](../../tools/componentizer/static_calls/indirect_calls.h).
[CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful diagnostic and execution scope;
this build failure introduces no separate project rule.

## Notice it early

Check the installed declaration and compile a minimal use when an API error
blocks a larger pass. Preserve the failed diagnostic and successful control
instead of treating a fixed build as evidence that the range rule is sound.

## Related lessons

[LLVM attribute API queries](llvm-string-parameter-attribute-query.md),
[allocated flexible-tail write spans](allocated-flexible-tail-write-span.md).
