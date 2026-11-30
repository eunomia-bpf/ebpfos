# Moving a selected mask across a loop call

**No product rule or WK admission gain.** Eight fixtures: ascending `[1,3,7,15,23,31,47,63]`/reversed masks × caller/callee placement × static/global linkage. Eight branches select mask, seed `seed ^ (0x9e3779b97f4a7c15 * (i+1))`, post-call addition `17*i+3`; one call/input. Caller passes masked count and seed; callee placement passes raw count, seed, mask and performs AND inside. Both apply `n & 63`, then unsigned `x = x * 1664525 + 1013904223`; noinline, unrolling disabled. Moving the pure operation preserves entry behavior; same native oracle. Masks define the toy operation, not Linux work limits.

LLVM 18.1.3/O2/BPF v3, ordinary program BTF; stock Linux 7.1.8 #10 (`2d3e88d9f`), one-vCPU KVM, 4 GiB; raw sys_enter/getpid. Optimized IR/disassembly retain one shared call/object. Static/global pair caller bytes match before relocation; callee bytes match exactly. Across placements: two scalar arguments/nine slots become three/ten; LLVM caller AND is 64-bit, callee AND 32-bit before final mask. Argument/width changes are included; bodies are not identical across placements.

**Eight loads passed; four globals retained named independent recurrence success.** Each matched 4,096 native C++ oracle cases: **32,768 total**. Every object: 71 emitted/loaded BPF slots.

| Mask assignment | AND placement | Callee arguments / slots | Processed instructions, static / global | Total / peak states, static | JIT bytes, either linkage |
|---|---|---:|---:|---:|---:|
| Ascending | Caller | 2 / 9 | 679 / 381 | 23 / 20 | 372 |
| Ascending | Callee | 3 / 10 | 686 / 381 | 24 / 23 | 371 |
| Descending | Caller | 2 / 9 | 668 / 381 | 20 / 18 | 372 |
| Descending | Callee | 3 / 10 | 676 / 381 | 20 / 18 | 371 |

AND movement adds seven/eight static processed instructions; globals stay 381, total/peak states 11/11. Maximum states/instruction: 4 caller statics/descending callee static, 5 ascending callee static, 3 globals. Whole-program statistics cannot count callee visits; neither placement reaches stock limits. Cycles/load time unmeasured; one-byte JIT reduction establishes no speedup.

Inputs: all branches, counts 0–63/large counts with matching low bits, four seeds (0, 1, all ones, mixing constant), large selectors; input fields unchanged. Complete 101/169-byte outputs retained in 8 MiB level-one logs. Bounded execution evidence, not general equivalence proof.

**Open:** callee masking did not remove [branch-loop-bounds](../../loops/branch-loop-bounds/analysis.md) static work; globals already had explicit source bounds. Equivalent entries/equal code sizes still differ in transport, width and proof counts ([lesson](../../../../../archive/lessons/px2-loop-mask-call-placement.md)). Counter-width effect untested.

**Evidence:** [compressed sources, IR/objects, byte comparisons, builds, KVM/verifier logs and native results](../../../../../results/proto-call-bound-mask-placement-20261010) (~2.7 MiB). Canonical image/library read in place; no canonical copies or whole-image batch.

[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-call-bound-mask-placement-rounds.md). [Preservation audit](../../../../../results/docs-cleanup-call-bound-mask-placement-20261010.tar.gz).
