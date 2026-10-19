# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,550/20,965 functions linked in place.** ≥260 witnessed at real entry across waves. Cost: PID getter 1.440–1.461× ordinary kernel-call loop; fsync task-view 1.049× syscall window (tmpfs); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

Since the last distinct value **3,549→3,550: +1/−0 linked; witnesses +0/−0** (RT +1). [Named changes and loss owners](linked-coverage/headline-rounds.csv).

[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): 566 entry checks (argument-zero 210), 220 runtime refusals; **337 missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): 7 have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.

P/SC context tightening, WK recount: **46 historical linked names withheld pending fresh body/entry readmission** ([source receipts](linked-coverage/context-receipts-withheld.csv));this is an eligibility withdrawal,not 46 newly observed verifier rejections.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 296/827 | ≥73 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | 211/1,684 | ≥29 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | 160/1,012 | ≥134 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,481 +1069 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,481,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

[Fresh context readmission](context-readmission/wk-context-readmission-20261018T230626Z/analysis.md):46 roots→22 context-entry/24 layout refusals. One real KVM checks22 compiled/12 own/11 complete;0 links. Native-call permission rejects11 objects,queued-write slowpath5.

Open-boundary whole image: **11,247 compiled /4,672 own admitted /4,594 complete loads;20,965/20,965 measured**. [Full census/RT offers](open-image/wk-open-image-20261018T152115Z/analysis.md). Checked native imports;source closure andentry execution separate.

Current emitted closure: [completed 20,965-name census](open-image/wk-open-image-20261018T152115Z/closure-completed/analysis.md) establishes1,585 artifact closures;1,585 exact-receipt reuse/0 fresh audits. Source equivalence and linked-artifact closure remain unproved;0 new links.

unverified: hint-able 2,860 / not hint-able 3,304 / unknown 411; hint ceiling 2,860 additional (conditional upper bound; later stops censored; 20,965/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261018T152115Z-hint-triage/analysis.md).

[P9 matched full](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/full-comparison-counts.csv):20,965 common;compiled11,187→11,247,own4,573→4,672,complete4,494→4,594. **99own/100load gains,0losses**;267own/268load cause changes,208PC changes. Scheduler +7logic/0wrappers. P9 verdicts10,788 reused/457 fresh. Recipes differ;not isolated rule effects.

Same census L1 image aa8331b8475b,4CPU/4GiB;inherited2,048-subprogram cap versus upstream256,unchanged1M instruction budget. Strict all-source closure andsource equivalence remain unproved. [Earlier structural stop](../../docs/history/wk-runs/wk-closure-causes-20261018T1800Z/analysis.md):2,442 exception-entry declarations,root fault reachability unproved.

[Current compiled/unlinked name join](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/analysis.md):8,029 whole-image/376 scheduler;1,411 complete loads without retained links. Scheduler leaders:native pointees90(V),complete/no entry82(RT/P),trust33(U). Recipes differ;not same-artifact link diagnoses. [Source-only dependency ranking](../../docs/history/wk-runs/wk-source-dependencies-20261018T1400Z/analysis.md):5,160 compiled roots reach uncompiled originals;queued_spin_lock_slowpath blocks4,741 compiled/562 BusyBox roots (planning scope).

[Normalized complete-object first causes](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/full-complete-first-causes.csv),16,371 failures:

| Cause | Functions | Owner |
|---|---:|---|
| Missing checked outside-original binding | 5519 | P |
| Source/native FUNC_PROTO ABI mismatch | 2219 | P |
| Live allocation lacks kernel storage | 1549 | U |
| Native pointee restriction | 1114 | V |
| Reference/trust obligation | 923 | U |
| Inline asm | 110 | P |
| Unimplemented opcode | 4 | U |
| Dependency not compiled | 0 | P/U/V/SC (callees) |

Dependency-not-compiled is0 inthis open-boundary recipe. [Inline-asm breakdown](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/full-inline-asm-breakdown.csv) retains mechanisms separately. The emitted audit has missing bodies led by__outb17,then MSR/CPUID/APIC7 each;[actual first-stop ranking](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/missing-body-first-stops.csv). Later stops are censored;the source-only uncompiled-callee ranking above is a separate planning scope.

**BusyBox:** all1,012 names measured:775 compiled/191 own/189 complete loads (registered-native calls satisfied);14 emitted no-native closures. [First stops](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/full-busybox-first-causes.csv) rank native binding/pointee/trust obligations. **7new own/7load admissions,0body regressions**;admitted past ABI4/trust2/storage1. 30cause/12position changes. Entry-evidence withdrawal13 isseparate;80% target810 remains unmet.

**Agent evolution:** [two-round loop](../eval/agent-evolution-memory-20261018/analysis.md),8KVM/42,080 real libsodium client jobs. Hook-free VMA predicate:35.817% lower full-job wall vs native/unchanged,48/48 wins;profile-derived cap64 kept for5,000 actual jobs (all retain33 VMAs;native31). Cap128 first gains36.586% butrolls back(payback). Incremental preparation/qualification14.697s vs32.008s projected;61.844s cumulative bootstrap unamortized. Global/explicit-unlock scope. [Real caller composition](../eval/agent-evolution-memory-20261018/callers/analysis.md):2new linked/witnessed names,27,806 compiled calls,5native-equal outputs. [2extra KVM](../eval/agent-evolution-memory-20261018/resource-control/analysis.md):admitted unbounded policy hitsENOMEM;cap64 completes65,658 protection pairs at unchanged default map limit. [Accounting per-task loop](../eval/agent-evolution-memory-20261018/accounting/analysis.md):−19.260% BusyBox gain,7/48 wins→rollback;5,000 future jobs native. Ordinary syscall0.979812×native;95ns selection bracket/502.211µs API. [Pipe](../eval/agent-pipe-capacity/analysis.md):5KVM/104 native dd/cmp jobs,native tuning8.006–8.185%;2helper admits,composed caller scalar→typed mutex refusal atPC23,0newlinks. [Cold trace](../eval/entry-switch-trace/analysis.md):9KVM/700 crypto jobs,35.543% priced gain;40mono stop-machine spans,common stopper median3.5–3.9µs,max1.052ms;not whole uninstrumented pause. Broader PoC8 unaccepted;binding price/private per-process path open. [File costs](../eval/task-select-timing/analysis.md) retain280ns cold span/51.306µs API,fsync1.049×native;not binding price.

Disk:61%;cache190/200GB,collector active. Older full-run units/objects retired4,914,323,456 allocated path bytes after1,003 pushed analysis/CSV checks;all20,965 verdict counts replay. Older cost duplicate exports retired12,296,192 bytes;20 tables replay. two owned builds:census<1GB+switch-trace<100MB;pipe build/load objects/duplicate exports retired60416000 allocated path bytes after push,11 tables replay;accounting build/9 duplicate views retired626720768 allocated path bytes after push,28 tables replay;readmission retired 23752704 allocated path bytes after push,6 tables replayed;post-push retirement queued. Two latest compressed full verdict corpora/current RT-offer source retained;canonical inputs borrowed. One WK publication per30minutes.
