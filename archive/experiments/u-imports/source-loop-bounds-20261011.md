# U: source upper bounds withheld

Raw: `results/u-source-loop-bounds-20261011/` (compressed, retained).
[Key data](source-loop-bounds-20261011.csv): 79 rows / 7,890 bytes.
Four loads in four-vCPU KVM, canonical-config L1 `3fde97bea`, LLVM 18.1.3.
The same 33 compiler products differ only in `loop-counts.so`; limits and
load protocol are unchanged. No whole-image run or source execution.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Expose LLVM's constant maximum backedge count, retaining source conditions and early exits | **0; candidate withdrawn.** `btf_name_valid_identifier`: baseline 8,193-jump rejection / 50,573 processed; candidate `infinite loop detected at insn 24` / 100,505. | No KVM execution; both reject. Host diagnostics compare 2,048 original/transformed pairs, including each early-exit position. |
| Same candidate, `__zone_watermark_ok` | **0.** Both reject at 8,193 jumps: baseline 323,444 processed; candidate 405,304. | No KVM execution; both reject. |

The identifier byte loop has a source maximum of 510 backedges, but the
separate BTF parent walk has no ScalarEvolution bound. Exposing the byte
bound reveals that remaining walk's rejection. The zone inner loop has
maximum two; its unrestricted outer loop has maximum 2,147,483,658 and is
left intact. A bound for one loop does not establish function termination.

Conditional entries required a preheader split for the selected loops;
unrelated pointer SSA was left intact. The emitted limit was LLVM's proved
source maximum, not the candidate's selection threshold. Every original
test and load remained. No pointer, nullability, capacity or lifetime fact
was added. The candidate source, binary and host checks are retained in raw;
the two product edits are withdrawn. Candidate/zone verbose logs exhaust
8 MiB (`ENOSPC`) while retaining their terminal rejection messages; this is
not an admission. Annotations **+0** (total **1**).

The two historical remote per-CPU regressions remain open: neither a mask
index below eight nor a loop bound supplies a valid remote destination.
Existing four halving-rule gains still await WK's containing full run.
