# Per-CPU read effects: candidate withheld

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Preserve complete scalar per-CPU read footprints and argument-free pointer-read summaries | 0 claimed; withheld: no matching read operation in five saved WK binding inputs | Five actual CORE bodies LLVM-verified; later MC output differs only in read metadata; 11 static/53 indirect compiler groups pass; no KVM |

WK discovers target sets **before** per-function MC lowering. The candidate
removes nine false writers after that lowering (five in `__schedule`, four in
`trace_buffer_unlock_commit_regs`), but changes none of the five saved WK
inputs. `ktime_get_with_offset` has no matching lowered read in either input;
the pointer-read extension also has zero coverage. Product code is restored.
APIC/clock remain open. The check's completed baseline, WK `052645`, recorded
**2,948 own-body / 2,729 closure-complete**. No new full run, admission or
execution is claimed by this check.

[Stage counts](cpu-read-stage-20261011.csv). Raw
`results/sc-cpu-read-effects-20261011/`, compressed after publication as
`results/sc-cpu-read-effects-20261011.tar.gz`, retains the withheld C++ patch,
frozen compiler variants, derived five-body inputs, commands, paired JSON/IR
and passing/failed controls. Inputs reference canonical IR/BTF and WK images
in place; hashes remain unchanged. Initial controls exposed an incorrect
aggregate cast on an argument-free emitter result; a diagnostic also needed
`Module.h`. Both failed attempts and corrected checks are retained.
