# Named-metadata iteration yielded a temporary pointer value

The [SC merge-dispatch preparation](../history/data/sc-merge-dispatch-20261010.md) retains LLVM 18's compiler error for `for (auto &row : named_metadata->operands())`: a non-const lvalue reference cannot bind the yielded temporary `MDNode *`. The diagnostic identifies the iterator's pointer value type. A later build log is empty, but this preparation snapshot retains no completed terminal control verdict.

Use the yielded pointer value when inspecting metadata nodes rather than binding a mutable reference to the iterator result. This is host C++ diagnostic code, with no change in callback or verifier semantics. Keep its initial build failure separate from the earlier executed control assertion and from any later completed query.
