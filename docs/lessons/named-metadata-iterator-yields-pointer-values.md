# Named-metadata iteration yielded a temporary pointer value

The [SC merge-dispatch preparation](../history/data/sc-merge-dispatch-20261010.md) retains LLVM 18's compiler error for `for (auto &row : named_metadata->operands())`: a non-const lvalue reference cannot bind the yielded temporary `MDNode *`. The diagnostic identifies the iterator's pointer value type. A later build log is empty, but this preparation snapshot retains no completed terminal control verdict.

Use the yielded pointer value when inspecting metadata nodes rather than binding a mutable reference to the iterator result. This is host C++ diagnostic code, with no change in callback or verifier semantics. Keep its initial build failure separate from the earlier executed control assertion and from any later completed query.

The producer's [completed comparison](../../experiments/sc-static-calls/MERGE-DISPATCH-20261010.md)
now retains all four terminal control verdicts and the passing existing compiler
suite, with an adjacent CSV. `control-build-first.log` records the iterator
failure; the corrected loop uses `auto *row`. `control-first.log` records a
separate assertion failure: LLVM debug-value intrinsics are also `CallBase`
instructions. Counting callable dispatch targets excludes `IntrinsicInst`;
the corrected control checks three direct targets and three switch cases.
These host fixes establish no stock admission or KVM execution.
