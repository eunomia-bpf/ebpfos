# BusyBox x86 operation frontier

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Exact trace-to-LTO joins: **1,077**. With the current generated KOperation table, **924** have at least one unmapped x86 form in their same-IR direct-call closure; **153** have none. In the saved baseline, **917** of these were marked `unmapped_x86_operation`. Relative to that baseline, **8** clear the x86 preflight and **15** enter it under the stricter descriptor-backed rules; these are preflight changes only. **51** functions have exactly one distinct unmapped form across the closure.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#frontier).
