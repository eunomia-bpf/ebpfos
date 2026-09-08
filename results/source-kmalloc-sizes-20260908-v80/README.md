# Compiled kmalloc size classes, 2026-09-08

Runtime cache plans now obtain size classes from the authenticated linked LLVM
kmalloc_info constant table and the compiled kmalloc_caches root extent. The
runtime's existing artifact() boundary authenticates the input. Table shape,
constant integer widths, extent and supported sizes are checked; no pointer
address, alias identity, authority or object lifetime is inferred. The existing
single-cache-type runtime restriction remains; this adds no provider/model gate.

Two tests (including changed size classes and rejection subcases) and the existing
runtime regression script pass. Actual extraction of13 v79 source classes matches
all retained v32 pool sizes and strides, including class2 size192. The current
runtime geometry is unchanged, so the known v79 KVM scalar-cache failure is not
rerun or claimed fixed. This removes an independently maintained Python size
formula; it is not a BusyBox execution or allocation-lifetime proof.

```sh
python3 tests/target-source-closure/test_kmalloc_sizes.py
python3 tests/target-source-closure/test_target_successor_runtime.py
```

actual-comparison.json retains the exact full-source hash and each comparison;
source-table-extract.ll is an excerpt, not a standalone LLVM module.
