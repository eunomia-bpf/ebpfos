# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,378/20,965 functions linked in place.** ≥240 witnessed at real entry across waves. Cost: PID getter 1.440–1.461× ordinary kernel-call loop; binding unmeasured; 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained; munmap 1.042× syscall via named link; binding unmeasured.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 299/827 | ≥74 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |
| VFS core fs/*.c | 198/1,684 | ≥27 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained |
| BusyBox paths | 165/1,012 | ≥141 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,518 +860 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,518,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

[Completed census](../../docs/history/wk-runs/wk-final-20261018T115713Z/analysis.md): **20,965 measured /11,187 compiled /4,573 own-body admitted /4,494 complete loads**;0pending. Real outlined helpers and checked native callees;no placeholder bodies. **All-eBPF closure-complete: unmeasured.** Same L1 image/4CPU/4GiB;inherited subprogram cap2,048 versus upstream256,instruction budget1M unchanged.

Historical d3897→e98bb recipes:compiled+93;own **243 gains/32 losses** ([losses/owners](../../docs/history/wk-runs/wk-final-20261018T115713Z/regressions.csv)). Compiler/entry interfaces differ;not isolated rule gains. Immediate checkpoint:19,520 common verdicts/positions unchanged;1,445 first measurements add682compiled/232own. P/SC adds14 checked links in3a6846d58;scheduler/BusyBox+0,witnesses+0 ([names](../../docs/history/wk-runs/wk-final-20261018T115713Z/linked-final-publication-additions.csv)). [Current U recovery](../../docs/history/wk-runs/wk-final-20261018T115713Z/regression-recovery-current.csv):24compile/21complete/3later ABI stops;10already-known links,0headline gain.

[Compiled without checked link evidence](../../docs/history/wk-runs/wk-final-20261018T115713Z/compiled-unlinked-current-classes.csv):8,109whole-image/373scheduler after RT’s42-name intake. Largest:1,456complete objects awaiting link evidence(RT),1,111native pointee(V),928trust/reference(U). Pending evidence is not an observed refusal;[79own-admitted roots fail in helpers](../../docs/history/wk-runs/wk-final-20261018T115713Z/own-admitted-load-refused.csv).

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

[Missing checked native targets by refused roots](../../docs/history/wk-runs/wk-final-20261018T115713Z/missing-native-targets.csv);[uncompiled callees](../../docs/history/wk-runs/wk-final-20261018T115713Z/uncompiled-callees.csv) empty in this open-boundary recipe,not a closure result. [Live frontier](open-image/wk-open-image-20261018T032107Z/frontier-analysis.md);[hint classification](../../docs/history/wk-runs/wk-open-image-20261018T032107Z-hint-triage/analysis.md).

Secondary admission cuts:current BusyBox765compiled/184own/182complete-load of1,012. [Round progress](../../docs/history/wk-runs/wk-final-20261018T115713Z/busybox-round-progress.csv):1,010common,0new admissions/0advanced(by class:none)/0regressed;2first measurements/0admitted. Retained strict different-recipe cuts:scheduler814/366/82closed ([classes](scheduler-bulk-bindings/gap/analysis.md)),VFS1,518/258/94 ([once](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md)),BusyBox931/185/19closed,goal810 ([blockers](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md)).

Usefulness:[shared task file](../eval/framework-task-file/analysis.md),2,400jobs/328,240compiled calls/0peer hits:one guarded proposal rejected,7.4% worse full exec/RPC,100future jobs native;native-label drift prevents causal attribution. [Task SQLite](../eval/framework-task-evolution/analysis.md):2.0% slower inner/4.1% slower RPC,0keeps. [Global memory](../eval/framework-evolution/analysis.md):35.8% less whole-job time,but0.639s future credit<17.925s cost,0keeps. [Accounting](../eval/accounting-agent-loop/analysis.md)/[pipe-exec](../eval/pipe-exec-global/analysis.md):4rejections each,pipe0hits. No headline gain from these trials. **PoC8 stopped/unaccepted** ([acceptance](../eval/agent-evolution/acceptance/analysis.md)).

[Resident task-view costs](../eval/framework-task-resident-cost/analysis.md):warm select32.501µs API median(26.071–80.572),cold first-command204.742ms(includes startup),restore193.854µs;one load/12switches per resident boot,492,360compiled calls/0peer hits. Unchanged dup3 window1.042×native/tar1.044×,with native drift visible. [Ordinary PID call](../eval/framework-measurement/analysis.md)1.440–1.461×native. Binding-only cost andisolated switching pause remain unmeasured.

Disk:[29 inactive WK/EV roots retired](../../docs/history/wk-runs/wk-results-retirement-20261018T1305Z/analysis.md):6,354,747,392allocated path bytes;27MB checked metadata/regression capsule,current corpus kept. Prior scoped retirement269,561,856bytes;both builds gone. Cache190/200GB,collector active. P9 epoch≥15:21UTC;one WK commit per30minutes.
