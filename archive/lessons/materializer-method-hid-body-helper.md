# A materializer method hid the function-body helper

A C++ helper can be visible at file scope yet hidden inside a class method with the same name. The selected-unit reader's body-loading call resolved to LLVM's value-materializer override instead, preventing a usable compiler build before any extraction or verification could run.

## What happened

On 2026-10-10, the first builds for [0cf6dff9](https://github.com/eunomia-bpf/ebpfos/commit/0cf6dff904b9e7208911bd89428af1b5762b3d3d) failed before the measured lazy-reader comparison. One attempt lacked repository libbpf include paths; the separate second failure was `batch_units.cpp:60:19: no viable conversion from llvm::Function to Value *` at `materialize(*f)`. Inside the class, lookup found `materialize(Value *value) override`, hiding the file-scope function-body helper. Raw `results/wk-20261010T110731Z/lazy-unit-extraction/build-second.log.gz` preserves that compiler error. The [analysis and adjacent CSV](../history/wk-runs/wk-20261010T110731Z-lazy-unit-extraction.md) retain both failures and the successful build.

The committed fix names the helper `materializeBody`, while retaining LLVM's required `materialize(Value *)` override in [batch_units.cpp](../../tools/componentizer/whole_kernel/batch_units.cpp). Eight host fixtures and the later 198-file readback passed. The selected 64-function comparison measured host extraction only; neither the failed build nor those controls supply KVM execution, new admission or a whole-image speedup. [Published scope](../history/wk-runs/wk-20261010T110731Z-lazy-unit-extraction.md).

## Root cause

The nested implementation used the same spelling for two different operations: LLVM value materialization and loading a function body. The diagnostic and final source support the name-lookup explanation; no runtime failure is inferred from an unusable build. [Failure and repair](https://github.com/eunomia-bpf/ebpfos/commit/0cf6dff904b9e7208911bd89428af1b5762b3d3d).

## Options and trade-offs

Explicitly qualifying the file-scope helper would preserve both interfaces at small effort, but leave their meanings easy to confuse. Naming the body operation separately makes lookup and intent clear without changing generated Linux code or the stock verifier. Renaming the override would break LLVM's interface; removing body loading would lose real callee/debug contracts and violate [Design P2/P4](../../docs/design.md). The chosen rename adds no runtime work. Its successful build is a prerequisite for the measured reader comparison, not an independently measured performance improvement.

## Decision and rule location

The distinct helper name and required override live in [batch_units.cpp](../../tools/componentizer/whole_kernel/batch_units.cpp). Faithful selected-body preparation remains under [Design Compilation](../../docs/design.md); [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failed-build and execution reporting. No new gate or verifier rule is needed.

## Notice it early

Build the actual C++ implementation containing the nested call before measuring extraction. When an argument unexpectedly targets a member signature, inspect name lookup as well as types. Preserve the failed compiler log and check that real referenced bodies are loaded before consuming their source contracts.

## Related lessons

[Eager image reading](eager-image-reading-for-selected-functions.md), [result publication before packaging](result-manifest-before-payload-completion.md), [failed producer artifacts](failed-producer-object-retention.md).
