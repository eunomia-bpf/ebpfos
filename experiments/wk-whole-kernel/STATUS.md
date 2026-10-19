# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,559/20,965 functions linked in place.** ≥262 witnessed at real entry across waves. Cost: PID getter 1.440–1.461× ordinary kernel-call loop; fsync task-view 1.049× syscall window (tmpfs); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

Since the last distinct value **3,558→3,559: +1/−0 linked; witnesses +0/−0** (P +1). [Named changes and loss owners](linked-coverage/headline-rounds.csv).

[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): 565 entry checks (argument-zero 209), 218 runtime refusals; **337 missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): 7 have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.

P/SC context tightening, WK recount: **46 historical linked names withheld pending fresh body/entry readmission** ([source receipts](linked-coverage/context-receipts-withheld.csv));this is an eligibility withdrawal,not 46 newly observed verifier rejections.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 296/827 | ≥73 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | 212/1,684 | ≥29 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | 160/1,012 | ≥134 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,481 +1078 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,481,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Open-boundary whole image: **375 own admitted /721 compiled /1,024 completed of20,965**;19,941 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261019T033119Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

unverified: hint-able 105 / not hint-able 225 / unknown 16; hint ceiling 105 additional (conditional upper bound; later stops censored; 1,024/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261019T033119Z-hint-triage/analysis.md).

Current emitted closure: [completed 20,965-name census](open-image/wk-open-image-20261018T152115Z/closure-completed/analysis.md) establishes1,585 artifact closures;1,585 exact-receipt reuse/0 fresh audits. Source equivalence and linked-artifact closure remain unproved;0 new links.

[P9 full delta](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/full-comparison-counts.csv): **+60 compiled / +99 own / +100 complete,0 losses**;10,788 reused/457 fresh verdicts. Scheduler gains7 logic/0 trace wrappers. Recipes differ;not isolated rule effects. Image aa8331b8475b,4CPU/4GiB,unchanged1M budget;inherited2,048-subprogram cap versus upstream256. P9 supervisor launched the next twice-daily epoch03:31UTC at0e82342b3;compilation/admission pending,canonical inputs unchanged.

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

Dependency0 belongs tothe open-boundary recipe. [Current source-only blockers](../../docs/history/wk-runs/wk-source-dependencies-20261019T0336Z/analysis.md):queued_spin_lock_slowpath reaches4,765 compiled/571 BusyBox roots;source counts overlap anddo not predict admissions. [Emitted missing-body ranking](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/missing-body-first-stops.csv):__outb17,MSR/CPUID/APIC7 each. [Compiled/unlinked scheduler join](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/analysis.md):376 names;native pointees90(V),complete/no entry82(RT/P),trust33(U). Different artifacts remain distinct diagnoses.

**BusyBox:** all1,012 measured;775 compiled/191 own/189 complete loads,declared-native calls satisfied;14 emitted no-native closures. **+7 own/+7 complete,0 body regressions**;past ABI4/trust2/storage1,30 cause/12 position changes. [Per-function first stops](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/full-busybox-first-causes.csv).80% target810 unmet;historical entry withdrawal13 isseparate.

**Main usefulness result:** [bounded agent loop, applications and costs](../eval/usefulness-main/RESULTS.md). [Hook-free memory loop](../eval/agent-evolution-memory-20261018/analysis.md):35.817% lower real libsodium job wall,48/48 wins;profile-derived cap64 kept for5,000 actual jobs. Cap128 rolled back(payback);14.697s marginal cost versus32.008s projected credit,61.844s cumulative bootstrap unrepaid. Global/unlocked-buffer scope;real caller composition adds2 linked/witnessed names. [Accounting per-task loop](../eval/agent-evolution-memory-20261018/accounting/analysis.md):−19.260% BusyBox gain→rollback,5,000 future jobs native. [Pipe](../eval/agent-pipe-capacity/analysis.md):native tuning8.006–8.185%,not replacement benefit;actual composed caller refuses scalar→typed mutex atPC23,0 new links.

**Matched costs:** [6KVM/600-job follow-up](../eval/entry-switch-kfunc/analysis.md):35.668% untimed application gain;instrumented kfunc publication1.37–1.69ms/restoration83.38–109.24ms medians. [Stock trace](../eval/entry-switch-trace/analysis.md):common stopper3.5–3.9µs median,max1.052ms. These are separate spans,not binding-only cost oruninstrumented whole pause. [Retained global selection](../eval/global-resident-versions/analysis.md):8KVM/600 jobs;warm API37.33→1.42ms,actual target loads10→2;37.366% application gain,0new names/proposals. **Broader PoC8 closed unaccepted at03:26UTC**:binding-only price,uninstrumented whole pause andprivate per-process memory path remain open.

Disk61%;P9 cache190/200GB,collector active. Retained-version build/8 duplicate exports retired50,200,576 allocated path bytes after push;23 tables replay. Two census builds<3GB each;older native.bc retained for scoped consumers. Last pushed cost build/6 duplicate exports retired43,970,560 allocated path bytes;16 tables replay. Superseded full-run units/objects retired4,941,160,448 allocated path bytes after1,002 pushed extract checks;all20,965 verdict counts replay. Earlier4.91GB intermediates also retired. Two latest compressed full corpora retained;canonical inputs borrowed. One WK publication per30min;retained-version step pushed0e82342b3;cleanup/current-state note queued for next batch.

**Current epoch prefix:** 1,024/20,965 measured;721 compiled/375 own/375 complete loads. Matched own +0/−4,complete +0/−4;9 position changes. BusyBox matched95:own +0/−1,complete +0/−1. [First stops andcrossed classes](open-image/wk-open-image-20261019T033119Z/delta/analysis.md).

**First new admission loss:** __bpf_trace_sched_compute_energy_tp,trace wrapper,PC45 pointer→scalar native packet contract(P/V);0 linked-name loss. Scheduler logic0/0,trace wrappers0/1 infirst192. [Actual receipts](open-image/wk-open-image-20261019T033119Z/delta/trace-regression.md).
