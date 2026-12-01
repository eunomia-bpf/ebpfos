# Large SmallVector elements need an explicit inline capacity

LLVM's default SmallVector capacity is a storage choice with a size guard. A large compiler record can fail that guard even though its elements and algorithm are valid. This is distinct from converting debug tuples into a vector or assuming random-access tuple iterators. [Recorded build failure](../../experiments/p-asm-files/shuffle-pressure-20261010.csv).

## What happened

On 2026-10-10 [c2dc96b96](https://github.com/eunomia-bpf/ebpfos/commit/c2dc96b96) retained `diagnostics/constant-build.log` in `results/p-shuffle-pressure-20261010.tar.gz`. LLVM 18.1.3 rejects `SmallVector<Shuffle>` because its 648-byte element fails the default-capacity assertion `sizeof(T) <= 256`. The same log retains other source-scope errors, so capacity was not the only failed-build diagnostic. The [SmallVector-capacity CSV row](../../experiments/p-asm-files/shuffle-pressure-20261010.csv) records an explicit `SmallVector<Shuffle,0>` build repair. Corrected shuffle candidates still failed SHA's BPF stack limit and were withheld; no guest or admission ran. [Producer report](../../experiments/p-asm-files/BATCH.md), [archive analysis](../history/data/p-shuffle-pressure-20261010.tar.gz.md).

## Root cause

The default template argument attempts inline storage and deliberately requires an explicit choice for unusually large elements. The diagnostic's `648 <= 256` comparison identifies this host-container problem. It says nothing about the BPF function's frame size: compiler heap/inline records and emitted BPF stack storage are different quantities. [Build and backend observations](../../experiments/p-asm-files/shuffle-pressure-20261010.csv).

## Options and trade-offs

Zero inline capacity avoids reserving a large record inside every vector and permits ordinary heap growth; nonempty vectors can incur allocation cost. An explicit positive capacity avoids some small-list allocations at the cost of that much inline host storage. Splitting the record or storing pointers could reduce container footprint but increases ownership/lifetime effort and may change locality. Those cost comparisons are inferred; the trial supplies no allocation benchmark. Altering LLVM's guard hides the storage decision and is unnecessary. These are C++ compiler implementation choices consistent with [Design P2/P9](../../docs/design.md), with no Linux effect, stock-verifier exception or measured BPF performance change.

## Decision and rule location

The private shuffle trial explicitly chooses zero inline elements. [Its report and CSV](../../experiments/p-asm-files/BATCH.md) own the repair; the optimization is withheld and no product-wide container policy is added. [CONTRIBUTING.md](../../CONTRIBUTING.md) keeps host builds distinct from KVM evidence.

## Notice it early

Read the exact template assertion and element size when a compiler record grows. Specify inline storage deliberately and check the actual emitted frame separately. Build against the project's LLVM version rather than assuming an API or storage default from another release. [Retained diagnostics](../../experiments/p-asm-files/shuffle-pressure-20261010.csv).

## Related lessons

[Debug tuple construction](llvm-debug-containers.md#llvm-debug-arrays-need-iterator-copy), [tuple iterator arithmetic](llvm-debug-containers.md#llvm-debug-tuple-iterator-not-random-access), [IRBuilder anchor lifetime](irbuilder-insertion-point-erased-by-rewrite.md), [vector stack pressure](assembly-stack-and-vectors.md).
