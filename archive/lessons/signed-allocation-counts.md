# Signed counts reached a host allocation warning

The [rung-2 exporter repair](../experiments/p-compiler/kallsyms-allocation/analysis.md)
records GCC rejecting the libbpf index draft's `calloc(obj->nr_extern, size)`:
range analysis included negative internal counts converted to large `size_t`
values, and the production allocation-size warning was fatal. Clang accepting
the same source did not establish that the default GCC route worked.

The index assigns each active entry completely before sorting, so it can use
the existing overflow-checked `libbpf_reallocarray(NULL, count, size)`. This
retains allocation failure and zero-count behavior without relying on a new
count cap or warning suppression. The existing alias/index unit uses optimized
GCC with the allocation warning fatal and includes zero/negative controls.
The production GCC exporter builds and its actual Native49 KVM load/export
passes. The body is not invoked; network-rung acceptance remains separate.

Use the module's existing checked-array allocator when its initialization
contract fits. Changing the compiler or casting a signed count alone does not
establish an allocation bound. The report retains the original GCC failure,
the independent Clang route and the repaired GCC result. Repository execution
and generic-mechanism requirements remain in [CONTRIBUTING.md](../../CONTRIBUTING.md).
