# In-place coverage, call cost and agent evolution

Open-boundary whole image: **289 own admitted /549 compiled /704 completed of20,965**;20,261 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261018T152115Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

[New P9 named-prefix delta](../../docs/history/wk-runs/wk-partial-comparison-20261018T1550Z/analysis.md):640common,compiled495→495,own254→259;5gains/0losses,5changed first causes/6changed PCs. Suffix pending;not isolated rule effects.

<!-- WK REAL ENTRY -->

**Whole image: 3,402/20,965 functions linked in place.** ≥244 witnessed at real entry across waves. Cost: PID getter 1.440–1.461× ordinary kernel-call loop; fsync task-view 1.033× syscall window (tmpfs); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 299/827 | ≥74 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |
| VFS core fs/*.c | 198/1,684 | ≥27 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained |
| BusyBox paths | 165/1,012 | ≥141 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,518 +884 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,518,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

[Completed census](../../docs/history/wk-runs/wk-final-20261018T115713Z/analysis.md): **20,965 measured /11,187 compiled /4,573 own-body admitted /4,494 complete loads**;0pending. Real outlined helpers and checked native callees;no placeholder bodies. **Call-free closure lower bound:1,490/20,965** ([exact admitted-root audit](../../docs/history/wk-runs/wk-call-free-closures-20261018T1536Z/analysis.md));19,475remain unassessed. No new link credit. Same L1 image/4CPU/4GiB;inherited subprogram cap2,048 versus upstream256,instruction budget1M unchanged.

Historical d3897→e98bb recipes:compiled+93;own **243 gains/32 losses** ([losses/owners](../../docs/history/wk-runs/wk-final-20261018T115713Z/regressions.csv)). Compiler/entry interfaces differ;not isolated rule gains. Immediate checkpoint:19,520 common verdicts/positions unchanged;1,445 first measurements add682compiled/232own. P/SC adds14 checked links in3a6846d58;scheduler/BusyBox+0,witnesses+0 ([names](../../docs/history/wk-runs/wk-final-20261018T115713Z/linked-final-publication-additions.csv)). [Current U recovery](../../docs/history/wk-runs/wk-final-20261018T115713Z/regression-recovery-current.csv):24compile/21complete/3later ABI stops;10already-known links,0headline gain.

[Compiled without checked links](../../docs/history/wk-runs/wk-link-frontier-20261018T1435Z/analysis.md):8,085whole-image/373scheduler. All1,433complete-object roots have actual entry refusals;leading contract,core-text,return-ABI andtrace-site classes now replace the undifferentiated pending bucket. Own/helper refusals retain their frozen causes andowners.

[Cause-only ranks](../../docs/history/wk-runs/wk-final-20261018T115713Z/cause-snapshot.csv),16,471 complete-object failures:

| Normalized first cause | Functions | Owner |
|---|---:|---|
| Outside original lacks checked native binding | 5483 | P |
| Source ABI differs from matching-image FUNC_PROTO | 2296 | P |
| Live Linux allocation lacks real storage | 1603 | U |
| Native pointee must be scalar/scalar-only struct | 1111 | V |
| Must be referenced or trusted | 940 | U |
| Inline asm (overlapping aggregate) | 76 | P/U/V/SC |
| Unimplemented opcode | 0 | P/U/V/SC |
| Dependency not compiled | 0 | P/U/V/SC |

[Missing checked native targets by refused roots](../../docs/history/wk-runs/wk-final-20261018T115713Z/missing-native-targets.csv);[uncompiled callees](../../docs/history/wk-runs/wk-final-20261018T115713Z/uncompiled-callees.csv) empty in this open-boundary recipe,not a closure result. [Source-IR dependency worklist](../../docs/history/wk-runs/wk-source-dependencies-20261018T1400Z/analysis.md):5,160compiled roots reach uncompiled originals;not lowered-object stops. [Live frontier](open-image/wk-open-image-20261018T032107Z/frontier-analysis.md);[hint classification](../../docs/history/wk-runs/wk-open-image-20261018T032107Z-hint-triage/analysis.md).

Secondary admission cuts:current BusyBox765compiled/184own/182complete-load of1,012. [Round progress](../../docs/history/wk-runs/wk-final-20261018T115713Z/busybox-round-progress.csv):1,010common,0new admissions/0advanced(by class:none)/0regressed;2first measurements/0admitted. Retained strict different-recipe cuts:scheduler814/366/82closed ([classes](scheduler-bulk-bindings/gap/analysis.md)),VFS1,518/258/94 ([once](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md)),BusyBox931/185/19closed,goal810 ([blockers](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md)).

Usefulness:[resident task file](../eval/framework-task-resident-evolution/analysis.md),5KVM boots/2,400jobs/328,240compiled calls/0peer hits:retained proposal rejected,15.9% worse full exec/RPC,100future jobs native;native drift prevents causal attribution. [SQLite](../eval/framework-task-evolution/analysis.md):2.0% slower inner/4.1% slower RPC,0keeps. [Global memory](../eval/framework-evolution/analysis.md):35.8% less whole-job time,but0.639s credit<17.925s cost,0keeps. [Accounting](../eval/accounting-agent-loop/analysis.md)/[pipe-exec](../eval/pipe-exec-global/analysis.md):4rejections each,pipe0hits. No headline gain from these trials. **PoC8 stopped/unaccepted**.

[Matched global file costs](../eval/named-file-costs/analysis.md):3leaf closures complete,syscall windows1.009–1.052×native,dd1.033×. [Successful task file costs](../eval/task-file-success-costs/analysis.md):4primary KVM boots/960selected+peer jobs/172,020compiled calls/0peer hits;6already-linked roots. tmpfs fsync1.033×syscall window,record job1.132×native;no benefit. Six-function resident selection58.526µs API median;isolated pause/binding cost unmeasured. Both studies retain failed initial cohorts.


Disk:[29old WK/EV roots](../../docs/history/wk-runs/wk-results-retirement-20261018T1305Z/analysis.md)6,354,747,392allocated path bytes retired;[old file raw](../eval/framework-task-resident-evolution/older-raw-retirement.csv)53,493,760more. Current corpus/derived regression capsule kept;resident build retired21,794,816allocated path bytes after push. [Older resident-cost raw](../eval/named-file-costs/older-raw-retirement.csv)60,772,352allocated path bytes retired;named-file build retired52449280allocated path bytes after push. [Older resident-evolution raw](../eval/task-file-success-costs/older-raw-retirement.csv)48,201,728allocated path bytes retired. [Three older completed raw cohorts](../eval/task-file-success-costs/historical-retirement.csv)75,202,560more allocated path bytes retired. Cache190/200GB,collector active. P9 epoch152115 active;one WK commit per30minutes.
