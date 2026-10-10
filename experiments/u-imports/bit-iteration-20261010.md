# Finite bit-mask iteration — candidate discarded

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Exact population-count progress for a mask that removes its BSF-selected bit; second variant also uses a SWAR bit-scan identity | **0 scoped**: `hrtimer_bases_first` remains rejected. Candidate removed; no product change or full-image run. | None: neither candidate admitted or executed. |

The selected core row in completed WK `001808Z` is a loop rejection with no
recorded blocking dependencies. A C++ LLVM matcher checked the complete lifted
BSF expression, both mask/index PHIs, the one-bit removal and zero-mask exit.
It preserved all source memory/call effects and derived progress from the
initial mask, with no guessed cap or new memory contract. One source body was
checked; this is neither a census nor a whole-image replay.

Four-vCPU canonical stock KVM, LLVM 18.1.3, WK `035509`'s frozen plugins and
current scoped recipe:

| Object | Body instructions | Actual load rc | Terminal diagnostic / processed instructions |
| --- | ---: | ---: | --- |
| Baseline (both guests) | 139 | -22 | `infinite loop detected at insn 68`; 151 |
| Exact remaining count | 163 | -28 | `The sequence of 8193 jumps is too complex.`; 123,052 |
| Exact count plus SWAR scan | 169 | -28 | `BPF program is too large. Processed 1000001 insn`; 1,000,001 |

Both candidate logs filled the loader's 8-MB buffer (8,388,607 bytes), so the
syscall reports **ENOSPC**, not a separately measured E2BIG return. Their tails
retain the stock terminal failures above; neither is an admission. Limits
were unchanged. The second optimized IR reconstructs `llvm.ctpop.i32` for the
population count and removes the redundant range mask; emitted count ranges
reach 255. Its equivalent scan also becomes the branch-tree lowering again.
An intermediate branch-free expression therefore did not survive the recipe.

[Four-row CSV](bit-iteration-20261010.csv) retains both baseline loads and
both failed candidates, object hashes and archive members. Raw:
`results/u-bit-iteration-20261010.tar.gz`, with retained
`results/u-bit-iteration-20261010/summary.json`: exact prototype source,
prepared single-function IR, stage commands/outputs, objects, guest commands,
serial/verifier logs and compiler identities. Source/plugin snapshots describe
the final candidate; the first candidate retains its transformed IR/object.
Canonical IR/BTF/image were
referenced in place; only the derived single-function unit is retained.
Initial missing-environment and matcher-API errors were observed before local
logging; `setup-observations.json` explicitly identifies that evidence limit.
