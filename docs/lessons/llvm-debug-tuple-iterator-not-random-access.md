# A debug tuple iterator did not support random-access addition

LLVM's debug type tuple exposes iteration and indexed wrapper access without promising random-access iterators. Using `begin() + 1` can stop the compiler build before any ABI output or verifier result exists.

## What happened

The 2026-10-10 [SRet repair](https://github.com/eunomia-bpf/ebpfos/commit/fce8ab11660a56b01dbf0fac0f4120ebd45f2535) retains an LLVM 18.1.3 build failure for tuple-wrapper iterator addition. The [report and CSV](../../experiments/v-verifier/INTEGER-SRET-ABI-20261010.md) cite failed `build-abi.log`, the corrected build and host ABI controls in `results/v-sret-results-20261010.tar.gz`. The [corrected C++ code](../../tools/componentizer/idioms/integer_result_abi.h) copies `signature[index]` for indices 1 through the tuple size, preserving the remaining source types after introducing the explicit result parameter. This host repair alone supplies no stock admission or execution.

## Root cause

The code assumed an iterator arithmetic operation absent from the supported API. It is distinct from the earlier [SmallVector constructor mismatch](llvm-debug-arrays-need-iterator-copy.md): a valid iterator range does not imply that its iterators support addition. The retained diagnostic and corrected indexed loop are the evidence, rather than a malformed Linux record or verifier rejection.

## Options and trade-offs

Indexed tuple access expresses this skipped-first-element copy with little effort and preserves all source parameter types. Advancing a supported iterator could also express it; copying to another vector first would add allocation and conversion work. Dropping remaining parameter descriptions would lose real call contracts. These are compiler-side choices with no BPF instruction, Linux behavior or measured runtime cost. Using the supported LLVM API fits [Design Compilation](../design.md); the later ABI repair still needs its separate stock and differential checks.

## Decision and rule location

The indexed copy lives in [the C++ integer-result pass](../../tools/componentizer/idioms/integer_result_abi.h). [AGENTS.md](../../AGENTS.md) owns honest host-versus-guest evidence; no additional gate or product rule is added.

## Notice it early

Check the actual iterator category and wrapper operations before skipping elements. Build against the project's LLVM headers, retain the first error and verify that every original parameter type survives the corrected copy.

## Related lessons

[Debug tuple to SmallVector](llvm-debug-arrays-need-iterator-copy.md), [metadata pointer values](named-metadata-iterator-yields-pointer-values.md), [native SRet convention](native-sret-is-still-an-aggregate-result.md).
