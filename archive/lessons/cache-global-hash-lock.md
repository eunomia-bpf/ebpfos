# One metadata lock serialized independent cache input reads

Content-addressed reuse still incurs filesystem and hashing work. A lock protecting a digest map should not also serialize reads of unrelated compiler units.

## What happened

Commit [14917cb4](https://github.com/eunomia-bpf/ebpfos/commit/14917cb4) records the October 10 repair and host control. The [WK cache implementation](../../tools/eval/whole_image/cache.py) owns it.

During WK's first single-plugin whole-image replay on 2026-10-10, `Cache.file` held the shared `RLock` while reading an input and computing its SHA256. Independent workers therefore could not hash different units concurrently. A controlled regression pauses the first actual file read until a second independent read starts: the retained implementation fails that control, while the repaired implementation passes and returns both expected content hashes. Subsequent lookups reuse those hashes without rereading either file.

[Control and result](../../results/wk-cache-hash-lock-20261010/result.json.gz), [executed source](../../results/wk-cache-hash-lock-20261010/control.py.gz), retained old method and compressed test output preserve the evidence. All 76 WK tests passed after the fix. This is a host concurrency control, not an admission gain or a measured whole-image speedup. The already running replay retains the prior implementation; its measured timing must remain distinguishable from a later run using this fix.

## Root cause

The global metadata lock enclosed slow input I/O and hashing as well as dictionary access. The repair checks the digest map under the lock, reads/hashes outside it, and publishes with `setdefault` under the lock. File stamps, content keys, compiler inputs and stock verdict keys are unchanged, as shown in the cited commit and control.

## Options and trade-offs

Keeping I/O inside the lock is simple and avoids duplicate first reads, but serializes unrelated units. Reading outside it permits independent work and adds a small publication step; concurrent first reads of the same immutable input may duplicate hashing while sharing the published digest. A per-file lock could remove that duplication at the cost of more lock bookkeeping; it was unnecessary for this demonstrated independent-file bottleneck. None of these host choices changes Linux semantics, the stock verifier or product runtime execution. The control establishes concurrency and digest reuse, not a quantitative throughput gain before measurement.

## Decision and rule location

[Design P9/Measurement](../../docs/design.md) owns actual rerun time and safe content reuse; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns stock semantics and honest measured scope. The compiler still uses frozen artifacts and checks its actual input dependencies; this change adds no runtime cache or verifier policy.

## Notice it early

Pause one actual file read until another independent read begins, then check both expected digests and subsequent no-read reuse. Inspect lock scope when a parallel compiler replay spends time on input hashing. Record whether the measured process started before the fix; an already running Python process does not adopt an edited method. The retained host control covers the observed lock bug without claiming an image speedup.

## Related lessons


[Offline cache validity](offline-cache-validity.md), [duplicate image batches](../../docs/dev/lessons/duplicate-image-batches.md), [shared build races](shared-build-output-races.md).
