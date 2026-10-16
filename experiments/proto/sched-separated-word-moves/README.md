# Select word moves across independent instructions

Question: can late MOV32 selection fold separated shifts without adding live
values or spills, after the adjacent-only rule left some pairs behind?

Setup: a generic C++ LLVM machine pass, the same two current RT prepared units
and composed arithmetic, LLVM 18 BPFv4, ordinary KVM verifier/JIT readback,
separate native scalar execution and RT's existing direct-binding protocol.
Canonical IR, BTF and images are read in place. No new timing study.

Result: `cputime_adjust` gains one additional fold across an independent shift:
358→357 JIT instructions, 1143→1138 bytes, nine spill slots and 20 stack accesses
unchanged. `vruntime_eligible` remains 185 instructions/686 bytes/two slots.
All 34 paired machine checks pass. Three compiled scalar forms each match
65,536 separate-native quotient/remainder records. Both transformed objects
publish/update/restore together under BusyBox; all six entry checks match.

What it teaches: register non-interference can recover a fold missed by an
adjacent-only rule. Target effect flags still stop motion: LLVM 18 marks
MOV_rr as having unmodeled side effects. The remaining projection crosses a
four-predecessor join and needs a separate proof across all incoming paths.
The longest counted two-divide path stays 266 instructions; no ns gain follows.

[Analysis](analysis.md), [body counts](selected.csv), [complete JIT ledger](instructions.csv),
[actual crossed instructions](crossed-window.csv), [U/V/P/RT shape](handoff.md).
Raw: `results/proto-sched-separated-word-moves-20261016-01/`.

Reproduce: `run.py --out results/<fresh-run> --stage build`, then `dump`,
`math --form native/allocated/adjacent/scan` as four calls, and `switch`;
finish with `report.py --out ...`. Use at most two guests concurrently.
`shape` resumes after the parent build. Owned `.build` trees: zero.
Borrowed image retains its historical 2048-subprogram cap; upstream parent
256 replay remains open. No verifier, JIT or budget changes.

[Finished raw output retired after push](cleanup.md); canonical inputs remain,
and PX2 retains zero owned `.build` trees.
