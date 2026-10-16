# Compose word arithmetic without assuming spill gains

Question: do the earlier arithmetic rules and MOV32 selection compose on RT's
current independent scheduler objects without adding register spills?

Setup: two retained RT units, the existing C++ division/product/decision/reuse
rules, and LLVM 18 BPFv4. Compare full native/JIT/caller instructions, early
MOV32 selection, and a new selection after register allocation. Run ordinary
verification, separate native arithmetic and BusyBox switching in KVM.
Canonical IR, BTF and images stay in place. No new timing study.

Result: early selection shrinks composed `cputime_adjust` from 362 to 354 JIT
instructions but increases spills from nine to ten slots and stack accesses
from 20 to 23. Later selection gives 358 instructions, nine slots and 20 stack
accesses. `vruntime_eligible` instead benefits more from early selection:
189→176 instructions and two→one slots, versus 185/two with later selection.
All three compiled arithmetic forms match 65,536 separate-native quotient/
remainder records each. Two later-selected objects switch/update/restore
under BusyBox with one journal; all six captured entry checks match.

What it teaches: fewer selected instructions can still add spills. A late
ordinary MOV32 peephole preserves allocation, but matches fewer sites. Neither
placement is uniformly best. No nanosecond gain or active-count growth follows.

[Analysis](analysis.md), [body counts](selected.csv), [complete instructions](instructions.csv),
[ordered edits](machine-edits.csv), [U/V/P/RT handoff](handoff.md).
Raw: `results/proto-sched-composed-word-arithmetic-20261016-01/`.

Reproduce from the repository root with `run.py --out results/<fresh-run>`:
stages `build`, `late`, `inspect`, `dump`, `dump-late`, `dump-allocated`, then
`math --form native/composed/move/late` as four calls, and `switch`. Finish
with `report.py --out ...`. Use at most two guests at once. Owned `.build`
trees: zero. Borrowed image retains its historical 2048-subprogram cap;
upstream parent 256 replay remains open. No verifier/JIT/limit changes.

[Finished raw output retired after push](cleanup.md); canonical inputs remain,
and PX2 retains zero owned `.build` trees.
