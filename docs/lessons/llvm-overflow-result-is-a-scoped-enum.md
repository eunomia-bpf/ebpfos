# LLVM's overflow result is a scoped enum

The first LLVM 18 build used `ConstantRange::NeverOverflows` and failed:
the enumerator belongs to `ConstantRange::OverflowResult`. The corrected
qualification builds. Two minimal syntax controls retain failure/success
verdicts independently of the product build.

[Analysis and CSV](../../experiments/sc-static-calls/ALLOCATED-TAILS-20261010.md).
Raw: `results/sc-allocated-tails-20261010.tar.gz`
(`overflow-enum-invalid.cpp`, `overflow-enum-invalid.log`,
`overflow-enum-valid.cpp`, `toolchain-checks.json`). No execution claim.
Use the declaring LLVM header's API; the source range implementation remains
in [indirect_calls.h](../../tools/componentizer/static_calls/indirect_calls.h).
