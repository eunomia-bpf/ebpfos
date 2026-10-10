# Local exchanges: historical compiler and stock-load evidence

Raw: `results/p-local-exchanges-20261008.tar.gz`. [Original key extract](p-local-exchanges-20261008.tar.gz.key.csv) retains source inventories, table distributions, commands and diagnostics. Saved schemas, complete small summaries/source and compressed stock records: [p-local-exchanges-20261008.tar.gz.schema.001.csv](p-local-exchanges-20261008.tar.gz.schema.001.csv). The recovery preserves the previous analysis's technical content; no new execution.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Bind unlocked XADD/CMPXCHG32/64 at actual addresses with existing span proofs | None in this saved WK family check | Family oracle lives in separate `results/p-local-exchanges-kvm-20261008.tar.gz`; not recovered or rerun here |

## Current result and open problems

The saved canonical-source comparison resolves assembly sites but does not measure whole-image admission. Its separate LFENCE-image comparison has different counts and remains a distinct cohort. The selected stock check rejects `perf_swevent_set_period`, `pt_update_head` and `task_clock_event_update` on nullable-pointer access/arithmetic. `rb_move_tail` stops at the global pointer-return ABI before its own-body check; it is unchecked, not a named-body rejection. Real dependency loads were deferred. Complete saved summaries and actual compressed stock records remain in the linked CSVs.

The initial family codegen fails; its empty final controller log is not evidence of successful execution. The [historical P account](../2026-10-10-p-inline-asm-rounds.md) cites the separate family oracle. This archive's LLVM 18.1.3/head `1b232238` and `.build/u-endstate-kernel` image/BTF/plugin identities remain in CSV; they are not today's WK guest. Host controls, replay compilation and fewer native-assembly sites do not establish boot, BusyBox or source equivalence.

## Table meaning and retention

The saved tables exactly match historical `e3a8a9736` ownership directives and `1f8543dc9` fixture data. Owned pointer/count declarations differ from `zero owner field`; decimal expected IDs belong to that fixture image. The two catalog tables have explicit distinct headers, confirmed by the saved C++ writer and image-ID consumer. Recipe proof labels establish no new proof or authority. The removed migration route is not restored.

All four table-schema notes are resolved. The old extractor's 900 KB threshold is not the repository's 1 MB limit: the unchanged original key CSV and every supplemental CSV satisfy that limit. Selected observations/distributions remain rather than complete large artifact lists or repeated-log ordering. No current tool consumer was found. Raw remains until this analysis and every companion extract are pushed and indexed; retirement still checks age. No compiler, verifier, whole-image batch or KVM ran here, and no canonical IR/BTF/image was copied.
## Retention

Raw removed after this analysis and its CSV were pushed (commit `1aeb9147`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
