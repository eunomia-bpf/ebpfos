# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,672/20,965 functions linked in place.** ≥274 witnessed at real entry across waves. Cost: mprotect path 1.068–1.177× ordinary syscall loop (memory predicate); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

Since the last distinct value **3,665→3,672: +7/−0 linked; witnesses +2/−0** (V +6, P +1). [Named changes and loss owners](linked-coverage/headline-rounds.csv).

[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): 519 entry checks (argument-zero 208), 154 runtime refusals; **337 missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): 7 have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.

P/SC context tightening, WK recount: **46 historical linked names withheld pending fresh body/entry readmission** ([source receipts](linked-coverage/context-receipts-withheld.csv));this is an eligibility withdrawal,not 46 newly observed verifier rejections.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 297/827 | ≥73 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | 220/1,684 | ≥31 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | 162/1,012 | ≥136 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,481 +1191 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,481,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Open-boundary whole image: **3,786 own admitted /8,806 compiled /15,488 completed of20,965**;5,477 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261019T033119Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

unverified: hint-able 2,149 / not hint-able 2,483 / unknown 388; hint ceiling 2,149 additional (conditional upper bound; later stops censored; 15,488/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261019T033119Z-hint-triage/analysis.md).

Current emitted closure: [completed 20,965-name census](open-image/wk-open-image-20261018T152115Z/closure-completed/analysis.md) establishes1,585 artifact closures;1,585 exact-receipt reuse/0 fresh audits. Source equivalence and linked-artifact closure remain unproved;0 new links.

[P9 full delta](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/full-comparison-counts.csv): Last full:11,247 compiled/4,672 own/4,594 complete loads. **+60 compiled / +99 own / +100 complete,0 losses**;10,788 reused/457 fresh verdicts. Scheduler gains7 logic/0 trace wrappers. Recipes differ;not isolated rule effects. Image aa8331b8475b,4CPU/4GiB,unchanged1M budget;inherited2,048-subprogram cap versus upstream256. P9 supervisor launched the next twice-daily epoch03:31UTC at0e82342b3;compilation/admission pending,canonical inputs unchanged.

[Normalized complete-object first causes](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/full-complete-first-causes.csv),16,371 failures;idioms only a breakdown:

| Cause | Functions | Owner |
|---|---:|---|
| Missing checked outside-original binding | 5519 | P |
| Source/native FUNC_PROTO ABI mismatch | 2219 | P |
| Live allocation lacks kernel storage | 1549 | U |
| Native pointee restriction | 1114 | V |
| Reference/trust obligation | 923 | U |
| Inline asm | 110 | P |
| Unimplemented opcode | 4 | U |
| Dependency not compiled | 0 | P/U/V/SC |

Dependency0 belongs tothe open-boundary recipe. [Current source-only blockers](../../docs/history/wk-runs/wk-source-dependencies-20261019T0336Z/analysis.md):queued_spin_lock_slowpath reaches4,765 compiled/571 BusyBox roots;source counts overlap anddo not predict admissions. [Emitted missing-body ranking](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/missing-body-first-stops.csv):__outb17,MSR/CPUID/APIC7 each. [Compiled/unlinked scheduler join](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/analysis.md):376 names;native pointees90(V),complete/no entry82(RT/P),trust33(U). Different artifacts remain distinct diagnoses. [Four-loss refresh](scheduler-loss-refresh/analysis.md): current-code check pending;exact undefined native operands retained.

**BusyBox:** all1,012 measured;775 compiled/191 own/189 complete loads,declared-native calls satisfied;14 emitted no-native closures. **+7 own/+7 complete,0 body regressions**;past ABI4/trust2/storage1,30 cause/12 position changes. [Per-function first stops](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/full-busybox-first-causes.csv).80% target810 unmet;historical entry withdrawal13 isseparate.

**Main usefulness:** [Agent loop, targets and costs](../eval/usefulness-main/RESULTS.md): memory cap64 **35.817%** lower libsodium job wall,48/48 wins,kept5,000 jobs;14.697s incremental cost/32.008s credit,61.844s bootstrap unrepaid. Unlocked hash transfer36.173–38.830%;sign/box<5%,locked negatives. [Unchanged packaged minisign](../eval/minisign-transfer-20261019/analysis.md):6KVM/2,400 jobs;all4 modes slower by0.209–3.282%,0/192 qualifying wins. Deployment−4.365%,0/16→rollback/256 actual future native jobs;77.930s charged/0credit. [Accounting batch](../eval/accounting-bulk-agent-20261019/analysis.md):6KVM/33,120 primary+native sibling jobs,all3 priced trials−17.854–−29.938%→rollback/15,000 actual future primary jobs native. Prior accounting−19.260%,tar0.049%,grep−2.188%→rollback. Private per-process helper selection open;pipe caller still refuses typed mutex atPC23. [Service agent](../eval/accounting-service-agent-20261019/analysis.md):+3.304%, +6.245%, -2.234%;0 future selected/15,000 native,joint/native1.046–1.142×,charged2043.3–2045.0s;provided IPC fixtures. [Packaged SQLite CLI](../eval/sqlite-cli-agent-20261019/analysis.md):global scan -4.211–-3.256%,0/3 keeps;future 0 selected/15,000 native;lookup 1.826–1.833×;task API absent. RT [packaged process groups](../rt-live/sqlite-cli-20261019-01-analysis.md):7.799/8.382% against native,7.046/7.352% against best uniform;no agent decision;losing tails retained. WK [process deployment](../eval/sqlite-process-agent-20261019/analysis.md):3/3 priced;native gain6.754–9.213%,0keeps;30000future pairs native,costs/5%-wins retained.

**Costs and limits:** [U broad cost study](../eval/overhead/scale-analysis.md):191/266 common observed body classes;binding unmeasured. [Matched mprotect path](../eval/mprotect-path-cost-20261019/analysis.md):6KVM/14.746M timed calls;unchanged/native1.068–1.177× unlocked,1.024–1.142× locked across3 copies;noop1.014–1.028×. Policy0.416–0.428× unlocked isintentional VMA work reduction,not application/binding gain. Accounting batch/native0.422–0.438× versus unchanged1.443–1.477× inordinary syscall loops;API0.500–0.559ms,not application/binding gain. API memory1.403–6.532ms;isolated binding/pause andprivate helper process selection remain open. [Earlier per-process SQLite](../eval/sqlite-agent-loop/analysis.md):scan5.710–6.927%,lookup24.52–25.03×;all4 trials reject atfixed256 horizon;separate e927 image.

Disk: P9 cache190/200GB,collector active;latest two full corpora,two active owned builds each<3GB. Canonical whole IR/BTF/images borrowed;[native-frame copy repair/73 controls](scheduler-loss-refresh/input-retention-controls.csv) applies tofuture inputs. [Pushed pipe raw](../eval/agent-pipe-capacity/raw-retirement.csv) retired15,282,176 allocated path bytes;earlier removals stay in source analyses.

**Current epoch prefix:** 15,488/20,965 measured;8,806 compiled/3,786 own/3,731 complete loads. Matched own +33/−57,complete +39/−58;231 position changes. BusyBox matched951:own +1/−9,complete +1/−9. [First stops andcrossed classes](open-image/wk-open-image-20261019T033119Z/delta/analysis.md). Scheduler logic +0/−3;trace wrappers +0/−1. [Losses, stops andowners](open-image/wk-open-image-20261019T033119Z/delta/regressions.csv).
