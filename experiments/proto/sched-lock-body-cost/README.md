# Direct scheduler lock-body costs

Question: do native lock calls or register spills explain the cost of five
previously untimed bodies in RT's current linked scheduler object?

Setup: RT's exact137-original ELF,18 support globals,372 source-write rows;
WK's latest completed scheduler table is215253Z. Separate native/compiled
KVM guests use identical valid C runqueues/current task, patched direct calls,
one TSC source and three resident copies. Normal verifier checks and limits
are unchanged. Unlocks, setup and complete-state comparisons are outside timing.

Median ns/source call in32-call windows, medians across input labels/copies:

| Body/path | Native | Compiled | Resolve both pointers first |
|---|---:|---:|---:|
| `raw_spin_rq_lock_nested` |6.88|7.50|7.50|
| `raw_spin_rq_trylock`, succeeds |6.88|8.13|7.81*|
| `raw_spin_rq_trylock`, fails |9.06|9.38|9.38*|
| `double_rq_lock`, same queue |8.13|9.69|9.06|
| `double_rq_lock`, distinct queues |13.13|14.22|14.38|
| `__cond_resched_lock`, retains lock |3.75|5.00|5.31*|
| `task_prio`, current task |2.81|5.31|4.69*|

`*` Unchanged machine bodies: timing differences are controls, not compiler
wins. Individual-call and batch-mean [tails](path-summary.csv) remain separate
in the five `latency-*.csv` files; the clock floor is not subtracted.

Result: **three KVM guests,16 complete-object admissions,225,600 matching
recorded windows /2,532,000 timed calls**. Resolving two pointer selections
before either lock call removes all three spill slots:24-byte frame→0,
16-byte spill payload→0, JIT301→266 B. Same-queue controlled median gain0.63ns;
distinct queues lose0.31ns. Existing0/1 native-return knowledge removes five
try-lock JIT bytes but has no consistent speed gain. Two invalid range controls
refuse before emission. No source effect, NULL check or native call is removed.

What it teaches: these uncontended lock bodies are close to native already.
Removing spills is not automatically faster. The larger measured costs in
this linked set remain wide division and repeated per-CPU scans. Earlier large
priority-callback costs belong to a function absent from this object.
[Analysis](analysis.md), [compiler shapes for U/V/P/RT](handoff.md),
[reproduction](reproduce.md), [whole-set inventory](inventory.csv).

Historical controlled coverage grows107→112/137;25 remain untimed, including
three always-trapping functions. This adds zero real entries. RT separately
has135 active together (93 logic/42 stubs),22 observed, one journal and BusyBox
rollback. Its observed spans and these controlled calls are distinct evidence.
Raw: `results/proto-sched-lock-body-cost-20261015-01/`.

WK225224Z completed during publication:233 own admissions overall. Three newly
timed lock bodies (`double_rq_lock`, `raw_spin_rq_lock_nested`,
`raw_spin_rq_trylock`) now stop **before checking** at native binding:
`btf_prototype: arg## fixed memory cannot erase typed write authority`.
They are admitted/executed in this frozen RT137 image, not in that newer
compiler/image pair. The conditional-lock and task-priority bodies remain
admitted. [Every retained member](latest-WK-readback.csv) records the change.
U/V/P must preserve the real typed runqueue/embedded lock and native write
contract; do not bypass the newer refusal to transplant these timings.

Finished raw output was removed after publication and a zero-reader check;
[retirement record](cleanup.md). Owned `.build` trees remain0.
