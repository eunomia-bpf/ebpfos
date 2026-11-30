# Branch-selected bounds at a shared loop call

Six fixtures/eight branches/one call per input: static/global pairs, uniform
mask 63, ascending `[1,3,7,15,23,31,47,63]`, or reversed list. Branch `i`
selects `seed ^ (0x9e3779b97f4a7c15 * (i+1))`, adds `17*i+3` after call.
Caller passes `raw_count & selected_mask`; pure noinline callee applies
`n & 63`, repeats unsigned `x = x * 1664525 + 1013904223`, unrolling disabled.
Masks define toy semantics, including large raw counts.

LLVM 18.1.3/O2/BPF v3/ordinary program BTF; canonical stock Linux 7.1.8 #10
(`2d3e88d9f`), one-vCPU KVM/4 GiB. Raw `sys_enter` filters `getpid`.
IR/objects retain one shared call; ascending/descending switches retain branches
and pre-call selected masks. Six identical nine-slot callees; caller bytes
match within static/global pairs before ELF relocations. Linkage/call metadata
differ; no bytecode rewrite/verifier change.

**Result:** six load; each global independently verifies named `recurrence`.
Each matches 4,096 native C++ cases executed in KVM: **24,576 total**;
count/seed/selector unchanged.

| Bound assignment | Emitted / translated slots | Processed instructions, static / global | Total / peak states, static | Total / peak states, global | JIT bytes |
|---|---:|---:|---:|---:|---:|
| Uniform 63 | 63 | 380 / 379 | 11 / 11 | 11 / 11 | 333 |
| Ascending list | 71 | 679 / 381 | 23 / 20 | 11 / 11 | 372 |
| Descending list | 71 | 668 / 381 | 20 / 18 | 11 / 11 | 372 |

Variable-bound global/static gaps: **298/287 processed instructions**, uniform
control one. Reversed masks change static work by eleven instructions/three
total states; global equal. Maximum states/instruction: 4 variable statics,
3 otherwise. Whole-program statistics do not identify callee-analysis counts
or first explored branch. Bound remapping changes selectors' operations;
programs are not equivalent variants differing only in layout.

Inputs cross every branch with 0–63/large raw counts covering those low bits,
four seeds (0, 1, all ones, mixing constant); large raw selectors exercise
masking. Level-one 8 MiB logs complete: 101/169 bytes, no budget failure.
Proof work/JIT sizes measured; execution cycles/load time unmeasured.

**Finding/open:** shared sites do not guarantee equal caller-context proof work.
Unlike [seed-selected control](../branch-loop-call-sites/analysis.md), differing
count bounds increase static proof cost for identical callee instructions.
Inference: differing loop-range contexts reduce reuse here. Global source
supplies its own bound ([caller bounds alone do not](../global-loop-bounds/analysis.md)).
Narrower runtime counts did not automatically cheapen verification.
No arbitrary Linux cap/product lowering/WK gain proposed.
[Lesson](../../../../../archive/lessons/px2-shared-call-loop-bounds.md).
Next: move equivalent mask selection into shared callee; measure call-boundary
placement's proof cost.

[Compressed raw](../../../../../results/proto-branch-loop-bounds-20261010) (~2.7 MiB):
executed sources/runner, optimized IR, exact objects/symbols/disassembly,
pair byte comparisons/summary, loader builds, KVM serial/archive, full verifier
logs, every native comparison/result. Canonical image/library read in place;
no IR/BTF/image copy or whole-image batch.
[Full report/reproduction](../../../../../archive/history/2026-10-10-proto-branch-loop-bounds-rounds.md).
[Preservation audit](../../../../../results/docs-cleanup-branch-loop-bounds-20261010.tar.gz).
