# Whole-image batch

<!-- WK REAL ENTRY -->
| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| kernel/sched | **239/827** | **61** fixed/any phase | Unmeasured |
| VFS core fs/*.c | **13/1,684** | **12** fixed/any phase | Unmeasured |
| Whole image | **342/20,965** | **147** fixed windows;153 any phase | Unmeasured |
| BusyBox paths | **133/1,012** | **115** fixed windows;121 any phase | Unmeasured |

RT+3 native-register arrivals:name_to_int,pcpu_next_fit_region,pcpu_next_md_free_region;**342 linked together**,+0 scheduler/+3 BusyBox/+0 VFS. Scheduler split194 logic/42 instrumentation/3 forwarders. All342 native symbols/7140 entry-byte checks match;pointer-result candidate still refuses. EV observes the exact retained339 set on the same9fee image:2 boots,64 jobs,1583 checks,213 observer skips(lower-bound counts). The3 arrivals have no measured hits;no per-call prices or new timing samples. [Independent runtime/phase/cohort readback andCSV](../../docs/history/wk-runs/wk-runtime-progress-20261015/linked342-readback.md). Prior1f prices stay scoped to that image. [Prior samples](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/prior-image-call-readback.md).
<!-- END WK REAL ENTRY -->

Target **kernel/sched (827 originals)**: **812 compiled/306 own-body admitted/81 closure-complete**,delta **+3/−1/0**,compiler05407d167/imageaeda2428a840. Own gains/losses:logic0/1;forwarders0/0;instrumentation0/0;init wrappers0/0. First stops:0 newly admitted/13 advanced/6 regressed.810 fresh verdicts,84.66min(over one-hour target). The loss dequeue_task_fair atPC49(U/V) is already RT-linked on a different graph/image;five other regressions stop before body checking. [Counts/actual loss/closure](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T221501Z/joined-readback.md). Active4dd5ebe17 compile checkpoint:**813/827,+1 logic(sched_balance_rq)/0 wrappers,0 losses**;own/closure pending.811 graphs:518 exact cached verdicts/293 fresh checks pending;64.0min before final verification already exceeds one-hour target. First batch completes;serial transfer dominated its tail. Verified lossless codec33.22→8.63MB on the same saved tar;future scheduler/BusyBox guest copies adopt it,with compiler/loader/objects fixed. [Control/override/CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/codec-activation.md). [Actual cache partition](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/cache-plan.md). [Every flag/real body/current callee rank](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/sched-compile/joined-readback.md).

**573 compiled-but-unlinked scheduler functions:**340 named rejects/117 unchecked/116 admitted runtime obligations. Cause-first leaders:pointee76(P),reference extent67(V),entry42(SC),dependency-not-compiled30(SCH/callee owners),trust29(U/V),typed-write25(U/V);inline asm0/unimplemented opcode0. Extent includes4 named rejects/63 unchecked;entry42 are own-admitted with runtime stops. [Every function/class/owner and actual refusal](scheduler-frontier.md). At that completed census,sched_balance_rq and wake_q_add each reach543 overlapping gap roots;the next compile checkpoint recovers sched_balance_rq. Current wake_q_add reaches710 of813 compiled roots(source-only,different denominator). Reach is not an admission gain. RT links every newly eligible function at the next switch point.

Scoped open boundary BusyBox: **928 compiled/187 own/18 closure of1,012(1.78%)**,delta0/0/0;compiler5b41ac32a/image56dee84a9d81. First stops:**0 newly admitted/0 advanced/1 regressed**,1 unordered cause change. irq_can_handle_pm becomes a pre-verifier unit ABI mismatch(SCH/P);handle_edge_irq changes write cause/PC(U/V);no admission loss,logic/wrapper gains0/0.916 reused/10 fresh verdicts.80% needs792 more closed;uncompiled console/semaphore callees each block964 overlapping paths. [All changed stops/cache scope](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z-result/joined-stop-changes.md).
Active BusyBox `20261016T235158Z`:compiler `f3b8d8801`,image `aeda2428a840`;compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z.md). Serial queue:verified8501 formatter-list guest;active pin unchanged.

**Next serial guest e77eaca3f9ca:**one4CPU/4GiB boot registers8501 IDs;7 guards/64 native outputs pass. Prior8471 IDs/20386 reachable prototype nodes,69 contracts and10813 final storage coordinates remain.30 typed formatter-list interfaces;P advances3 scoped bodies/0 admissions. Both future queues supersede8471 andcoalesce committed P/SCH/U changes;active/RT pins stay fixed. [Verified bootstrap/queue/CSV](../../docs/history/wk-runs/wk-formatter-catalog-20261017T005847Z/handoff.md).

Focused U private slots:1 consumer and3 caller graphs advance;SCH source CPU:3 roots advance. **0 new admissions/links**,both rwlock controls retained. Actual next stops:NULL vprintk contract(P/U),task trust(U/V),callback-static(SC/P/U/V),typed-write(U/V). [26 final receipts/8 log retries andowners](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/late-rules-readback.md). Serial successors coalesce both rules;primary counts above remain unchanged. SC prepares48 native slots(38 forwarders/10 logic) from56 already-own-admitted gap functions;slot consumer/context transport remain,0 links. [Joined causes/owners](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-221501/entry-padding-handoff.md).

SCH immutable-table paired cohort:**6 logic own-admission gains/0 wrapper gains,1 complete graph,0 links**. Five graphs stop in real trace providers(P/V);the admitted __accumulate_pelt_segments provider has no native symbol in either actual image. [24 named loads/10 diagnostic retries/provider handoff](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/immutable-tables-readback.md). Primary census remains pending. Later SCH CPU-offset joins newly admit2 complete logic graphs(update_rq_clock,cpu_util),0 wrappers/0 links;update_group_capacity retains its destination-write stop(U/V). [Six actual loads/real global providers](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/cpu-joins-readback.md).

VFS core **fs/*.c:** **1,518 compiled/258 own/94 closure of1,684**,one-shot compiler c6d99311d/image4523b5a21be1;57 reused/1,233 fresh. Causes:dependency349/ABI219/storage98. Uncompiled ___d_drop446/free_vfsmnt378/alloc_vfsmnt181 roots(overlap). [Counts/classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md).

**Whole image143402:** **17,720 compiled/3,996 own/2,017 closure of20,965**,delta−427/+299/−1,228;own972 gains/673 losses,logic54/20,forwarders40/0,instrumentation1/0. Changed compiler2896cca7973c/image5b663475275d. [Counts/classes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md).

| Normalized whole-image cause | Functions |
|---|---:|
| dependency not compiled | 9,344 |
| unresolved indirect call target set | 2,092 |
| native pointee must be scalar/scalar-only struct | 615 |
| reference extent cannot be determined | 486 |
| unmaterialized native function address | 485 |
| invalid scalar memory access | 318 |
| must be referenced or trusted | 282 |
| map write forbidden | 252 |
| native source ABI differs from image FUNC_PROTO | 237 |
| inline assembly: POP64r requires lowering | 22 |
| unimplemented opcode | 0 |

Uncompiled __traceiter_mmap_lock_released,missing bound tracepoint,asm_exc_invalid_op each block15,492 roots(overlap). Loads require real compiled global callees;missing bodies mean dependency-not-compiled. [Full ranking](../../docs/history/wk-runs/wk-20261015T143402Z.md).

**Full054519 interrupted:**17,739 original+427 auxiliary bodies compiled;3,205 original compiler failures/21 declared native originals. Actual dependency stops201 originals+5 dispatch auxiliaries;source-only __console_unlock reaches14,942 overlapping roots. [All20,965 flags/classes/callees](../../docs/history/wk-runs/wk-20261016T054519Z-compile-readback/analysis.md). Sole watcher remains active but exact deleted ed055/b289 image/BTF restoration is required;own/closure unmeasured. [Blocker/evidence](../../docs/history/wk-runs/wk-full-input-loss-20261016.md).

Cache190.00GB/200GB;latest collector released2.018GB,two full raw directories retained. Scoped manifest now records actual LLVM emitter;active snapshots stay fixed. [Tool/collector extract](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/emitter-manifest.md). [Actual cache/queue/retirement](../../docs/history/wk-runs/wk-string-catalog-20261017T000152Z/handoff.md). Historical **2,048 subprogram cap versus upstream256**,budgets unchanged. [Stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md),[limit readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).

<!-- WK HUB BOARD -->
Six scoped native hubs remain+0 compiled/+0 own/+0 closure. [Separate bounded evidence](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).
<!-- END WK HUB BOARD -->
