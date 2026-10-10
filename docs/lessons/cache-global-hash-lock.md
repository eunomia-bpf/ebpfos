# One metadata lock serialized independent cache input reads

Content-addressed reuse still incurs filesystem and hashing work. A lock protecting a digest map should not also serialize reads of unrelated compiler units.

## What happened

During WK's first single-plugin whole-image replay on 2026-10-10, `Cache.file` held the shared `RLock` while reading an input and computing its SHA256. Independent workers therefore could not hash different units concurrently. A controlled regression pauses the first actual file read until a second independent read starts: the retained implementation fails that control, while the repaired implementation passes and returns both expected content hashes. Subsequent lookups reuse those hashes without rereading either file.

[Control and result](../../results/wk-cache-hash-lock-20261010/result.json.gz), [executed source](../../results/wk-cache-hash-lock-20261010/control.py.gz), retained old method and compressed test output preserve the evidence. All 76 WK tests passed after the fix. This is a host concurrency control, not an admission gain or a measured whole-image speedup. The already running replay retains the prior implementation; its measured timing must remain distinguishable from a later run using this fix.

## Cause and repair

The global metadata lock enclosed slow input I/O and hashing as well as dictionary access. The repair checks the digest map under the lock, reads/hashes outside it, and publishes with `setdefault` under the lock. File stamps, content keys, compiler inputs and stock verdict keys are unchanged. Two concurrent first reads of the same immutable input may duplicate hashing; they still share the published digest. That small potential duplication trades against serializing every independent unit. It does not establish a quantitative throughput gain before measurement.

[Design P9/Measurement](../design.md) owns actual rerun time and safe content reuse; [AGENTS.md](../../AGENTS.md) owns stock semantics and honest measured scope. The compiler still uses frozen artifacts and checks its actual input dependencies; this change adds no runtime cache or verifier policy.

## Related lessons

[Offline cache validity](offline-cache-validity.md), [duplicate image batches](duplicate-image-batches.md), [shared build races](shared-build-output-races.md).
