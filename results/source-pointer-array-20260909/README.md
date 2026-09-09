# LLVM pointer-array storage closure

The production analysis previously descended only through structs, so it could
not analyze a pointer-array slot. It now uses LLVM ABI element stride and typed
initializers for nested arrays and structs, including aggregate-zero pointers.
Scalar-only arrays are not expanded. Existing closed storage, executed prior
store, lifetime and escape requirements remain in force.

28 production-pass tests pass. The nested-array test lowers a selected slot,
verifies LLVM, compiles the transformed function and executes choices yielding
11,29,11. Other slots remain separate. Partial writes, unknown array indices,
out-of-bounds offsets, and allocator results without lifetime evidence reject.

Actual v82 LLVM replay produces zero materialized loads and passes LLVM
verification. In particular kmalloc_caches remains an exported dynamic table:
array layout support does not grant it a closed publication/lifetime contract.
No changed canonical workload, new KVM run, admission success or BusyBox execution
is claimed. Retain the v82 scalar R6 failure and the latest constructor-corrected
runtime for the remaining implementation.
