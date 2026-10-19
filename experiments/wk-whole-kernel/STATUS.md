# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,579/20,965 functions linked in place.** ≥262 witnessed at real entry across waves. Cost: mprotect path 1.068–1.177× ordinary syscall loop (memory predicate); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

Since the last distinct value **3,568→3,579: +11/−0 linked; witnesses +0/−0** (U +9, P +2). [Named changes and loss owners](linked-coverage/headline-rounds.csv).

[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): 555 entry checks (argument-zero 209), 208 runtime refusals; **337 missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): 7 have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.

P/SC context tightening, WK recount: **46 historical linked names withheld pending fresh body/entry readmission** ([source receipts](linked-coverage/context-receipts-withheld.csv));this is an eligibility withdrawal,not 46 newly observed verifier rejections.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 297/827 | ≥73 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | 213/1,684 | ≥29 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | 160/1,012 | ≥134 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,481 +1098 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,481,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Open-boundary whole image: **1,206 own admitted /2,087 compiled /3,712 completed of20,965**;17,253 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261019T033119Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

unverified: hint-able 319 / not hint-able 525 / unknown 37; hint ceiling 319 additional (conditional upper bound; later stops censored; 3,712/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261019T033119Z-hint-triage/analysis.md).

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

**Main usefulness:** [bounded agent loop, targets, applications and costs](../eval/usefulness-main/RESULTS.md). Memory cap64:35.817% lower libsodium job wall,48/48 wins,kept5,000 jobs;14.697s marginal cost versus32.008s credit,61.844s bootstrap unrepaid. [Kept-policy transfer](../eval/agent-applications-20261019/analysis.md):6KVM/3,600 library-client jobs;unlocked keyed authentication36.173–38.830%,48/48 wins;sign/box<5%,all locked negative;0new proposals/names. Accounting BusyBox−19.260%→rollback. [New GNU tar/grep loop](../eval/agent-atime-20261019/analysis.md):11KVM attempts/21,040 successful jobs;tar0.049%,0/16 qualifying wins,grep−2.188%→rollback/5,000 future native jobs. Charged1255.983s measured lower bound versus0.096s credit;native noatime separate. Global memory/file scope;private per-process helper selection open. Pipe native tuning8.006–8.185% isnot replacement benefit;typed mutex caller stopPC23 persists.

**Costs and limits:** [Matched mprotect path](../eval/mprotect-path-cost-20261019/analysis.md):6KVM/14.746M timed calls;unchanged/native1.068–1.177× unlocked,1.024–1.142× locked across3 copies;noop1.014–1.028×. Policy0.416–0.428× unlocked isintentional VMA work reduction,not application/binding gain. API1.403–6.532ms;isolated binding/pause andprivate helper process selection remain open. [Earlier per-process SQLite](../eval/sqlite-agent-loop/analysis.md):scan5.710–6.927%,lookup24.52–25.03×;all4 trials reject atfixed256 horizon;separate e927 image.

Disk60%; P9 cache190/200GB, collector active. Retired the older full raw corpus:666,112,000 allocated file-path bytes after all20,965 verdict rows matched pushed extracts. Two latest full corpora and one active census build below3GB remain; canonical inputs borrowed. Finished file build, older census SDK and11 duplicate exports retired1,053,417,472 allocated path bytes after push;25 tables replay.

**Current epoch prefix:** 3,712/20,965 measured;2,087 compiled/1,206 own/1,197 complete loads. Matched own +17/−13,complete +19/−14;48 position changes. BusyBox matched175:own +0/−1,complete +0/−1. [First stops andcrossed classes](open-image/wk-open-image-20261019T033119Z/delta/analysis.md). Scheduler logic +0/−3;trace wrappers +0/−1. [Losses, stops andowners](open-image/wk-open-image-20261019T033119Z/delta/regressions.csv).

**First new admission loss:** __bpf_trace_sched_compute_energy_tp,trace wrapper,PC45 pointer→scalar native packet contract(P/V);0 linked-name loss. Scheduler logic0/0,trace wrappers0/1 infirst192. [Actual receipts](open-image/wk-open-image-20261019T033119Z/delta/trace-regression.md). [P scoped recovery](../p-asm-files/native-scalar-alias-20261019/analysis.md):1 trace wrapper/0 logic;entry still refuses6 used args,0new links. Frozen prefix unchanged.

Latest application-transfer build/six duplicate exports retired74899456 allocated path bytes after push;14 packed tables replay. One active census build remains.
