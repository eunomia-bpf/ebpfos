# A runtime generator maintained its own kmalloc size formula

An independently maintained allocator size formula can drift from the configured Linux source even when its current output happens to match. Source constants and root extents should determine the generated representation.

## What happened

The [September 8 size-class record](https://github.com/eunomia-bpf/ebpfos/blob/bdb83ee9/results/source-kmalloc-sizes-20260908-v80/README.md) removed the separate Python size formula. Runtime cache plans instead consumed the linked LLVM kmalloc_info table and compiled kmalloc_caches extent. Actual extraction produced 13 classes matching all retained v32 pool sizes/strides, including class 2 at 192 bytes; two tests and the runtime regression passed. `actual-comparison.json` and `source-table-extract.ll` retained the comparison, the latter explicitly an excerpt rather than a standalone module. No incorrect prior size was demonstrated; geometry remained unchanged, the scalar-cache KVM failure was not rerun, and no allocator or BusyBox execution was claimed.

## Root cause

The documented maintenance defect was a second formula outside the compiled source. Future drift is an inference, while removing that formula and matching the actual table are observed host checks. Table shape and size extraction do not establish pointer aliasing, authority or object lifetime.

## Options and trade-offs

Keeping a small copied formula is easy initially but duplicates Linux configuration and size-class knowledge. Extracting actual compiled constants costs LLVM analysis and handles the configured source definition directly. A fully compiled allocator and bootstrap avoids the persistent generated substitute but requires complete source closure and stock admission. More hashes or a provider gate would not prove lifetime. Today Python is limited to orchestration/reports/tests and product transformations are C++; this historical generator repair established neither product speed nor live allocation correctness.

## Decision and rule location

The historical formula was removed; the frozen-runtime path was retired. [Design Compilation, Bootstrap and P4](../design.md) owns actual source definitions and initialization; [AGENTS.md Product architecture](../../AGENTS.md) owns compiled kernel semantics. General allocator bootstrap and lifetime remain open.

## Notice it early

Compare every generated size class and array extent with the actual configured source IR. Keep a matching numeric table separate from proof of object production, ownership and cleanup.
