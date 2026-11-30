# Branch loop bounds — retained report

Commands retain their original repository working-directory context.

## Original README

# Branch-selected bounds at a shared loop call

**Question:** Does one shared static call still avoid extra stock verifier work when its loop count has different branch-selected bounds?

**Setup:** Six source fixtures, eight branches and one call per input: static/global pairs with uniform count mask 63, ascending masks `[1,3,7,15,23,31,47,63]`, or that list reversed. Branch `i` also selects seed `seed ^ (0x9e3779b97f4a7c15 * (i+1))` and post-call addition `17*i+3`. The caller passes `raw_count & selected_mask` to a pure noinline unsigned recurrence. The callee itself applies `n & 63`, then repeats `x = x * 1664525 + 1013904223`, without unrolling. These masks define the toy operation, including its behavior on large raw counts.

LLVM 18.1.3/O2/BPF v3, ordinary program BTF, canonical stock Linux 7.1.8 #10 (`2d3e88d9f`), one-vCPU KVM, 4 GiB. Raw `sys_enter` entry filters to `getpid`. Every optimized IR/object retains one shared call; ascending/descending switches remain branches, with a selected mask applied before the call. **All six nine-slot callee bodies are byte-identical; caller bytes match within every static/global pair before ELF relocations.** Linkage/call metadata differ. No bytecode rewrite or verifier change.

**Result:** All six loaded; every global retains named independent `recurrence` success. Each matched 4,096 native C++ oracle cases executed in KVM, **24,576 total**, with count/seed/selector fields preserved.

| Bound assignment | Emitted / translated slots | Processed instructions, static / global | Total / peak states, static | Total / peak states, global | JIT bytes |
|---|---:|---:|---:|---:|---:|
| Uniform 63 | 63 | 380 / 379 | 11 / 11 | 11 / 11 | 333 |
| Ascending list | 71 | 679 / 381 | 23 / 20 | 11 / 11 | 372 |
| Descending list | 71 | 668 / 381 | 20 / 18 | 11 / 11 | 372 |

Variable bounds leave the global/static gap at **298 or 287 processed instructions**, compared with one for the uniform control. Mapping the same set of masks to reversed branch indices changes static work by eleven instructions and three total states; global work stays equal. Maximum states per instruction are 4 for variable-bound statics, 3 otherwise. Whole-program statistics do not identify the exact number of callee analyses or the first explored branch. Remapping bounds also changes each selector's operation; this is not a comparison of equivalent programs differing only in layout.

Inputs cross every selected branch with counts 0–63 and large raw counts covering the same low bits, and four seeds (0, 1, all ones and the mixing constant). Large raw selectors exercise selector masking. Level-one logs use an 8 MiB buffer, retain complete 101/169-byte outputs, and show no budget failure. Proof-work counts and JIT sizes are measured; execution cycles and load time are not.

**What it teaches:** A shared call site alone does not guarantee equal proof work across caller contexts. Unlike the [seed-selected branch control](../../experiments/proto/archive/loops/branch-loop-call-sites/analysis.md), different count bounds make static verification more expensive than independent verification of identical instructions. Inference: caller contexts carrying different loop ranges reduce reuse in this fixture. A global can avoid that context-dependent cost because its own source supplies a bound; [caller bounds alone do not supply one](../../experiments/proto/archive/loops/global-loop-bounds/analysis.md). Narrower runtime counts did not automatically make verification cheaper. No arbitrary Linux cap, product lowering or WK admission gain is proposed. [Lesson](../lessons/px2-shared-call-loop-bounds.md).

**Raw:** [results/proto-branch-loop-bounds-20261010/](../../results/proto-branch-loop-bounds-20261010) (~2.7 MiB, compressed): executed sources/runner, optimized IR, exact objects/symbols/disassembly, pair byte comparisons in the summary, loader builds, KVM serial/archive, full verifier logs, all native comparisons and results. Canonical image/library read in place; no canonical IR/BTF/image copy or whole-image batch.

```sh
python3 experiments/proto/archive/loops/branch-loop-bounds/run.py --out results/proto-branch-loop-bounds-rerun
```

Next: move the equivalent selected-mask operation into the shared callee and measure whether its placement across the call boundary changes proof work.
