# Named-metadata iteration yielded a temporary pointer value

An LLVM iterator can yield a node pointer by value. Binding a mutable reference to that yielded value fails compilation even though inspecting the pointed-to metadata is valid.

## What happened

On 2026-10-10 [ae317c9d3](https://github.com/eunomia-bpf/ebpfos/commit/ae317c9d3f69611e12a51884d9e2d6ef178958ae) published the corrected SC control. The [preparation record](../history/data/sc-merge-dispatch-20261010.md) retains LLVM 18's error for `for (auto &row : named_metadata->operands())`: a non-const lvalue reference cannot bind the temporary `MDNode *`. The [completed report and CSV](../archive/experiments/sc-static-calls/MERGE-DISPATCH-20261010.md) retain all four terminal controls and the existing passing suite; raw `results/sc-merge-dispatch-20261010.tar.gz` retains `control-build-first.log`. The corrected loop uses `auto *row`. The earlier preparation's empty later build log was insufficient to establish that completed result.

## Root cause

The iterator result is a pointer value, not a mutable pointer slot in the range. The retained compiler diagnostic identifies that API mismatch. A separate target-count assertion involved [debug intrinsics counted as calls](debug-intrinsics-are-callbase.md); repairing iteration alone would not resolve that assertion.

## Options and trade-offs

Copying the yielded pointer with `auto *` expresses inspection directly and costs no metadata-node copy. A const reference could bind a temporary but suggests a reference lifetime/slot that this inspection does not need. Building a copied container adds allocation and maintenance without repairing any compiler semantics. None changes Linux behavior, stock acceptance or runtime performance; this is host C++ compiler testing. Using LLVM's real API fits [Design compiler implementation](../../docs/design.md) and avoids a textual metadata parser.

## Decision and rule location

The corrected metadata inspection lives in [the existing C++ control](../../tools/componentizer/indirect_calls/test_read_residences.cpp). [Design](../../docs/design.md) owns the compiler architecture; this toolchain fact needs no additional repository rule. Completed host controls still grant no stock admission or KVM execution.

## Notice it early

Inspect the iterator's yielded type before choosing a reference declaration. Build the exact supported LLVM version and retain the first diagnostic; require explicit terminal control verdicts beyond an empty build log.

## Related lessons

[Metadata operands are not a mutable range](llvm-metadata-operands-are-not-mutable-range.md), [debug-array iterator copying](llvm-debug-containers.md#llvm-debug-arrays-need-iterator-copy), [debug intrinsics counted as calls](debug-intrinsics-are-callbase.md), [callback field alternatives](equal-storage-graphs-do-not-close-callback-merge.md).
