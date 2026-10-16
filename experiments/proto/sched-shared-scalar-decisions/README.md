# Share paired scalar selection decisions

Question: can two integer selections using the same comparison share one
branch, removing repeated comparisons in scheduler division normalization?
Earlier prototypes narrowed the arithmetic but left both selections separate.

Setup: a generic C++ LLVM transform on the pure arithmetic helper, inlined
into the same retained RT scheduler object. Compare ordinary JIT/native/caller
code and separate KVM arithmetic runs. Both scalar fixtures use BPFv3.
Timing studies stay stopped. No product or kernel changes.

Result: `cputime_adjust` drops **394→369 instructions,1266→1197 JIT bytes**.
Four comparisons and four jumps disappear. The normalization region's source
attribution drops46→22 instructions. Stack accesses fall26→25; ten spill slots
remain. The emitter no longer resolves the same comparison twice for a pair.

Three positive and nine negative compiler controls pass. Each BPF form matches
all65,536 separate native quotient/remainder records, including every
normalization shift. Four complete-object loads pass. The same135 bindings
switch with one journal, zero observers/errors and540 matching entry records.
No new source-hit or speed claim is made.

What it teaches: keep related scalar results in one control-flow decision.
A smaller arithmetic region still leaves word division, checked reads and
register saves far above the native single DIV's instruction count. Static
counts do not establish the few-nanosecond target.

The borrowed image retains its historical2048-subprogram cap, upstream parent
256. No check/limit changes here; loads remain diagnostic pending coherent
256-cap replay. RT owns growth of the complete active scheduler set.

[Analysis](analysis.md), [exact U/V/P/RT shape](handoff.md),
[body counts](selected.csv), [every instruction](instructions.csv),
[machine edits](machine-edits.csv), [reproduction](reproduce.md).
Raw: `results/proto-sched-shared-scalar-decisions-20261016-01/`.

Finished raw output was retired after analysis/CSV push and zero readers;
[retirement record](cleanup.md). Owned `.build` trees remain0.
