# A single LLVM struct element selected the packed overload

The first erased-producer control build passed `{pointerType}` to LLVM 18's
`StructType::get(context, ...)`. C++ considered the `bool isPacked` overload
and rejected narrowing the pointer to bool. An explicit `ArrayRef<Type *>`
selects the element-list overload. The same build also needed casts from
IRBuilder's `CallInst *` results to `MemTransferInst *` and `MemSetInst *`
when querying intrinsic effects.

The [group report and CSV](../archive/experiments/sc-static-calls/ERASED-PRODUCERS-20261014.md)
retain the failed build in `results/sc-erased-producers-20261014/evidence.tar.gz`
(`initial-build-controls-before.log`) and subsequent successful controls.
These are compiler API failures, separate from admission and execution.
