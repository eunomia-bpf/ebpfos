# Scoped compiler revision omitted its consumed header

Raw: `results/wk-20261012T115821Z/hub-build-header-readback/`. [CSV extract](wk-20261012T115821Z-hub-build-header-readback.csv).

The [actual scoped failure](wk-hubs-20261012T150401289592Z.md) at pushed compiler `5edbfcd28044fd60120ebb6ccec903527e2b8d8d` stops during the static-call tool's Clang dependency scan, before any selected-unit verdict. The independent host readback captures that exact committed source snapshot and repeats `clang++-18 -MM`: exit 1, `'asm_runtime_sites.h' file not found`. Its committed `asm_function_lifter.h` includes that file, while the consumed header is absent from that commit. Raw `diagnostic.txt.gz`, `result.json.gz` and `readback.py.gz` preserve the diagnostic, argv and reader. This adds no compiler code generation or KVM execution, and no hub admission/closure result.

The later pushed revision `57a8cdd9889156187a330de206e7bcea2546c75c` commits the header blob `c6be82c24be1640b5141c960435a52411e6e92ad`; the live watcher is measuring that revision. Its results must establish the later verdict independently. Retain the last completed board until then; never mix the later header into the earlier compiler and label it an exact-commit check. The sole full run remains on its frozen compiler/guest and keeps preparing real load objects.
