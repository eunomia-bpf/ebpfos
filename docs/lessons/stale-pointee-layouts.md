# Opaque pointers hid incompatible source layouts

LLVM opaque pointers can hide a caller/callee disagreement about the layout of the object they share, even when both callable ABIs appear identical.

## What happened

The 2026-10-05 [LK STATUS archive](../history/toolchain-before-end-state/lk-native-routes/STATUS.md), stale source-pointee layout section, records the old linker accepting a caller storing `{100, 7}` and a callee reading the reversed layout: linked host result 100 versus source result 7. Same-size recursive records and array dimensions reproduced the defect. The repaired comparison refused stale layouts while matching layouts/aliases passed twenty-four host cases. This is observed host miscompilation, not KVM execution.

The same type-identity mistake appeared in the 2026-10-05 [source-record analysis](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-SOURCE-RECORDS.md): matching names and storage sizes assigned native descriptions to different same-size fields and rejected valid duplicates. The first record-only repair still let typedefs bypass comparison. Eight final structural controls required a unique full graph for records and aliases. Descriptions changed in 23 modules and declined overall; all loaded sections and terminal decisions remained the same across 100 objects, zero admissions. Raw: `results/v-btf-source-records-20261005.tar.gz`. This is a repair of descriptive analysis, not new pointer authority. Early controls must include both direct and typedef-wrapped same-size reordered layouts.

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
