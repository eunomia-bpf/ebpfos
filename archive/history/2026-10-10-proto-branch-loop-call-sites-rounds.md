# Branch loop call sites — retained report

Commands retain their original repository working-directory context.

## Original README

# Branch-local loop calls merged before verification

**Question:** Does placing the same bounded-loop call inside every switch branch, rather than after the switch, produce separate call sites and repeated stock proof work with LLVM 18/O2?

**Setup:** Twelve small source fixtures: 2/8/32 branches, static/global linkage, and branch-local/shared source calls. Each input executes one call. Branch `i` selects seed `seed ^ (0x9e3779b97f4a7c15 * (i+1))` and adds `17*i+3` after the call. The pure noinline callee masks its count to six bits, then repeats unsigned `x = x * 1664525 + 1013904223`, without unrolling. The mask defines the toy operation. Caller snapshots volatile inputs before branching. Ordinary program BTF; LLVM 18.1.3/O2/BPF v3; canonical stock Linux 7.1.8 #10 (`2d3e88d9f`), one-vCPU KVM, 4 GiB. Raw `sys_enter` entries filter to `getpid`; level-one logs use an 8 MiB buffer. No bytecode rewrite or verifier change.

**Result:** LLVM merged **every branch-local source version to one call** before BPF code generation. Optimized IR selects the arguments and post-call constant before a shared call. All twelve objects have one call and one identical nine-slot callee body. At 8 and 32 branches, branch-local/shared source pairs have byte-identical callers before relocations; the two-branch callers differ in bytes but have equal sizes and proof counts. Thus this setup cannot measure distinct emitted call sites against a shared site.

All twelve loaded and matched **86,016 native C++ oracle results in KVM**. Each source layout gives the same following measurements; every global retains named independent `recurrence` success.

| Branches | Emitted / translated slots | Processed instructions, static / global | Total / peak states, static | Total / peak states, global | JIT bytes |
|---:|---:|---:|---:|---:|---:|
| 2 | 31 | 359 / 349 | 9 / 9 | 8 / 8 | 181 |
| 8 | 62 | 378 / 375 | 11 / 11 | 11 / 11 | 329 |
| 32 | 182 | 497 / 492 | 23 / 23 | 23 / 23 | 1,055 |

Maximum states per instruction are 4 for the two-branch static fixtures, 3 otherwise. At 32 branches the static proof uses only five more processed instructions than independent global verification. These are proof-work counts, not execution-cycle or load-time measurements. The logs are complete; no fixture approaches the stock instruction-work limit.

Native inputs cross every selected branch with counts 0–63 and large raw counts covering the same low bits, and four seeds (0, 1, all ones and the mixing constant). Large raw selectors exercise masking as well. Each object matches `512 * branches` cases, with count/seed/selector fields preserved. This is bounded differential evidence, not a general equivalence proof.

**What it teaches:** Source call locations do not determine stock verifier call sites. The compiler already made both source layouts converge, and the resulting static proof work stayed close to independently verified global work. This differs from [repeated-loop-calls](../../experiments/proto/archive/loops/repeated-loop-calls/analysis.md), where each input executes all calls and the emitted call sites remain distinct. This pure fixture does not show that effectful Linux calls can be merged or supply a product lowering/WK fix. The intended distinct-versus-shared comparison remains unmeasured. [Lesson](../lessons/px2-branch-call-merging.md).

**Raw:** [results/proto-branch-loop-call-sites-20261010/](../../results/proto-branch-loop-call-sites-20261010) (~6.7 MiB, compressed): executed sources/runner, optimized IR, objects, symbols/disassembly, shape analysis, loader builds, KVM serial/archive, full verifier logs, native comparisons and summary. Canonical image/library read in place; no canonical IR/BTF/image copy or whole-image batch.

```sh
python3 experiments/proto/archive/loops/branch-loop-call-sites/run.py --out results/proto-branch-loop-call-sites-rerun
python3 experiments/proto/archive/loops/branch-loop-call-sites/analyze.py --out results/proto-branch-loop-call-sites-rerun
```

Next: with branch-selected loop bounds instead of branch-selected seeds, does one shared static call still avoid repeated loop analysis?
