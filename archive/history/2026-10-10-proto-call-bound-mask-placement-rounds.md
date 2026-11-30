# Call bound mask placement — retained report

Commands retain their original repository working-directory context.

## Original README

# Moving a selected mask across a loop call

**Question:** Does moving an equivalent selected-count-mask operation from the caller into a shared callee reduce stock verifier work?

**Setup:** Eight small source fixtures: ascending masks `[1,3,7,15,23,31,47,63]` or their reversed assignment, caller/callee mask placement, and static/global linkage. Eight branches select the mask, seed `seed ^ (0x9e3779b97f4a7c15 * (i+1))` and post-call addition `17*i+3`; each input executes one call. Caller placement passes `raw_count & selected_mask` and the seed. Callee placement passes raw count, seed and mask separately and performs the AND inside. Both then apply `n & 63` and repeat unsigned `x = x * 1664525 + 1013904223`, with noinline and loop unrolling disabled. Moving this pure operation preserves the entry's source behavior; both variants use the same native oracle. The masks define the toy operation and are not added limits on Linux work.

LLVM 18.1.3/O2/BPF v3, ordinary program BTF, canonical stock Linux 7.1.8 #10 (`2d3e88d9f`), one-vCPU KVM, 4 GiB. Raw `sys_enter` entry filters to `getpid`. Optimized IR and disassembly retain one shared call in all eight objects. Within every static/global pair, caller bytes match before relocations and callee bytes match exactly. Across placements, the callee changes from **two scalar arguments/nine slots to three arguments/ten slots**. LLVM emits the register AND as 64-bit in the caller, 32-bit inside the callee before the final `& 63`. Thus this experiment includes the argument and instruction-width changes caused by the move; it is not a comparison of identical instruction bodies across placements.

**Result:** All eight loaded; all four globals retained named independent `recurrence` success. Each matched 4,096 native C++ oracle cases in KVM: **32,768 total**. Every object emitted and loaded 71 BPF instruction slots.

| Mask assignment | AND placement | Callee arguments / slots | Processed instructions, static / global | Total / peak states, static | JIT bytes, either linkage |
|---|---|---:|---:|---:|---:|
| Ascending | Caller | 2 / 9 | 679 / 381 | 23 / 20 | 372 |
| Ascending | Callee | 3 / 10 | 686 / 381 | 24 / 23 | 371 |
| Descending | Caller | 2 / 9 | 668 / 381 | 20 / 18 | 372 |
| Descending | Callee | 3 / 10 | 676 / 381 | 20 / 18 | 371 |

Moving the AND increased static work by **seven/eight instructions**, while global work stayed at 381. Global total/peak states are 11/11 throughout. Maximum states per instruction are 4 for caller statics and descending callee static, 5 for ascending callee static, 3 for all globals. Whole-program statistics do not identify individual callee visits. Neither placement reaches a stock limit. Proof work and JIT length were measured; execution cycles and load time were not.

Inputs cross every selected branch with counts 0–63 and large raw counts covering the same low bits, and four seeds (0, 1, all ones and the mixing constant). Large raw selectors exercise masking. Count/seed/selector fields also remained unchanged. Level-one logs use an 8 MiB buffer and retain complete 101/169-byte outputs. Native comparisons are bounded execution evidence, not a general compiler-equivalence proof.

**What it teaches:** Moving the mask into the callee did not remove the extra static work seen in [branch-loop-bounds](../../experiments/proto/archive/loops/branch-loop-bounds/analysis.md). Equivalent entry behavior and equal total code size still had different argument transport, instruction width and proof counts. Both globals already had their own explicit source bound, so the move did not improve independent admission or work. A one-byte JIT reduction does not establish a speedup. No product lowering or WK admission gain is claimed. [Lesson](../lessons/px2-loop-mask-call-placement.md).

**Raw:** [results/proto-call-bound-mask-placement-20261010/](../../results/proto-call-bound-mask-placement-20261010) (~2.7 MiB, compressed): exact executed sources/runner, optimized IR, objects/symbols/disassembly, argument and pair-byte measurements, loader builds, KVM serial/archive, full verifier logs, all native comparisons and results. Canonical image/library read in place; no canonical IR/BTF/image copy or whole-image batch.

```sh
python3 experiments/proto/archive/native-abi/call-bound-mask-placement/run.py --out results/proto-call-bound-mask-placement-rerun
```

Next: for the same bounded operation, does a 32-bit versus 64-bit loop counter change stock proof work or JIT size?
