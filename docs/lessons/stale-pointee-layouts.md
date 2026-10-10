# Opaque pointers hid incompatible source layouts

LLVM opaque pointers can hide a caller/callee disagreement about the layout of the object they share, even when both callable ABIs appear identical.

## What happened

The 2026-10-05 [LK STATUS archive](../history/toolchain-before-end-state/lk-native-routes/STATUS.md), stale source-pointee layout section, records the old linker accepting a caller storing `{100, 7}` and a callee reading the reversed layout: linked host result 100 versus source result 7. Same-size recursive records and array dimensions reproduced the defect. The repaired comparison refused stale layouts while matching layouts/aliases passed twenty-four host cases. This is observed host miscompilation, not KVM execution.

## Root cause

Opaque LLVM pointer types omitted source pointee structure from ordinary ABI checks. The source report identifies the missing layout comparison.

## Options and trade-offs

Comparing scalar call types is cheap but insufficient. Comparing only total size misses reordered fields. Recursive source/BTF layout comparison costs analysis effort and catches the observed bug without inventing runtime provenance. Joint type-version publication adds migration/quiescence effort but preserves Linux field meaning. It fits P4/P5; comparisons have build/load cost, while direct calls retain performance.

## Decision and rule location

[Design type versions and one live shared layout](../design.md) owns compatibility. [AGENTS.md](../../AGENTS.md) permits checks that catch observed bugs, including this mismatch.

## Notice it early

Test equal-size field reorder, nested pointer records and changed array dimensions. Keep typedef/file-name differences separate from true layout meaning.

## Related lessons

[function type safety units](function-type-safety-units.md), [debug type recovery](debug-type-recovery.md), [measurement identity drift](measurement-identity-drift.md).
