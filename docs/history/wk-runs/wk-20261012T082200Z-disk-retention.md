# WK cache-only disk retirement

Raw host evidence is under `results/wk-20261012T082200Z/disk-retention/`; adjacent CSV extracts `inventory.json.gz`. This is storage housekeeping, with no new compiler or KVM verdict. All owned pending implementation/results were already pushed before this step; foreign checkout changes remain untouched.

At inventory, shared disk usage is 93%. Compressed P9 records occupy 7,452,229,632 allocated bytes (1,640,717 files); the historical comparison archive occupies 4,407,304,192 bytes; published completed run `wk-20261012T032234Z` occupies 1,584,586,752 bytes. Planned actions: move generated compressed records to host scratch using the existing blob-backing approach; compact historical per-function rows to names and three verdict flags; retire completed raw payloads after their analyses and CSVs are pushed. Active full/scoped inputs are preserved. Legacy verdict-key migration still reads origin serials for guest settings. Canonical IR/BTF/images are never copied.

Fourteen focused host controls pass: failed publication preserves raw, unverified/active work survives, named historical deltas survive compaction, legacy guest settings survive retirement, and lost scratch record backing causes cache misses and permits new measured records. The first added-test invocation used a wrong relative working directory and ran no new test; the corrected invocation passes.

The current controller's compressed snapshot and audit remain until its queued replay/kernel boundary is consumed. Historical analyses identify retired raw honestly; compaction does not re-audit old executions or establish closure beyond the recorded graph. Cache scratch is rebuildable and may disappear. Actual migration, compaction and disk outcomes are pending.
