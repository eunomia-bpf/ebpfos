# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,696/20,965 functions linked in place.** ≥279 witnessed at real entry across waves. Cost: mprotect path 1.068–1.177× ordinary syscall loop (memory predicate); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

Since the last distinct value **3,695→3,696: +1/−0 linked; witnesses +0/−0** (P +1). [Named changes and loss owners](linked-coverage/headline-rounds.csv).

[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): 508 entry checks (argument-zero 208), 152 runtime refusals; **329 missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): 7 have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.

P/SC context tightening, WK recount: **46 historical linked names withheld pending fresh body/entry readmission** ([source receipts](linked-coverage/context-receipts-withheld.csv));this is an eligibility withdrawal,not 46 newly observed verifier rejections.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 297/827 | ≥73 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | 225/1,684 | ≥31 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | 163/1,012 | ≥136 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,481 +1215 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,481,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Open-boundary whole image: **490 own admitted /863 compiled /1,280 completed of20,965**;19,685 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261019T194106Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

unverified: hint-able 117 / not hint-able 242 / unknown 14; hint ceiling 117 additional (conditional upper bound; later stops censored; 1,280/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261019T194106Z-hint-triage/analysis.md).

**Last full census:** 11,229 compiled / 4,643 own admitted / 4,570 complete loads; own +46/−75 and complete +53/−77 versus its predecessor. [All 20,965 matched verdicts and loss owners](open-image/wk-open-image-20261019T033119Z/delta/analysis.md).

Current emitted closure: [completed 20,965-name census](open-image/wk-open-image-20261019T033119Z/closure-completed/analysis.md) establishes1,599 artifact closures;1,429 exact-receipt reuse/170 fresh audits. Source equivalence and linked-artifact closure remain unproved;0 new links.

[P9 epoch delta](open-image/wk-open-image-20261019T194106Z/delta/analysis.md): **Current epoch prefix: 1,280/20,965;863 compiled/490 own/490 complete loads.** Matched compiled +0;own +1/−0,complete +2/−0;211 position changes. Scheduler logic +0/−0;trace wrappers +1/−0. [Losses/stops/owners](open-image/wk-open-image-20261019T194106Z/delta/regressions.csv). Recipes differ,not isolated rule effects. Same aa8331 image,4CPU/4GiB,1M budget;inherited2048 subprogram cap versus upstream256. 19,685 pending,excluded from losses. [P9 load use](open-image/wk-open-image-20261019T194106Z/delta/cache-use.csv):331 reused/532 fresh verdicts;0 stop before load.

[Current complete-object first causes](open-image/wk-open-image-20261019T194106Z/delta/complete-first-causes.csv),790 measured failures;ranked by normalized cause;idioms only a breakdown:

| Cause | Functions | Owner |
|---|---:|---|
| Missing checked outside-original binding | 223 | P |
| Source/native FUNC_PROTO ABI mismatch | 129 | P |
| Native pointee restriction | 98 | V |
| Live allocation lacks kernel storage | 50 | U |
| Reference/trust obligation | 41 | U |
| other: # type=scalar expected=fp | 23 | V |
| Inline asm | 6 | P |
| Unimplemented opcode | 0 | U |
| Dependency not compiled | 0 | P/U/V/SC (callees) |

Dependency0 belongs tothe open-boundary recipe. [Current source-only blockers](../../docs/history/wk-runs/wk-source-dependencies-20261019T0336Z/analysis.md):queued_spin_lock_slowpath reaches4,765 compiled/571 BusyBox roots;source counts overlap anddo not predict admissions. [Emitted missing-body ranking](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/missing-body-first-stops.csv):__outb17,MSR/CPUID/APIC7 each. [Compiled/unlinked scheduler join](../../docs/history/wk-runs/wk-prefix-20261018T231607Z/analysis.md):376 names;native pointees90(V),complete/no entry82(RT/P),trust33(U). Different artifacts remain distinct diagnoses. [Four-loss refresh](scheduler-loss-refresh/analysis.md):1/4 own admitted viaexact KVM reuse,trace wrapper+1/logic+0;entry register-limit refusal,0newlinks. [Current pipe cut](pipe-current-refresh/analysis.md): 40/44 compiled, 11 own, 2 closures; 0 new links.

**BusyBox:** 95/1,012 measured;80 compiled/33 own/33 complete loads,declared-native calls satisfied. **Own +0/−0;complete +0/−0.** Past classes: none;0 cause/34 position changes. [Each first stop](open-image/wk-open-image-20261019T194106Z/delta/functions.csv);[crossings](open-image/wk-open-image-20261019T194106Z/delta/admitted-past-class.csv). 80% target810;linked counts above;entry withdrawal remains separate.

**Main usefulness:** [Loop and all applications](../eval/usefulness-main/RESULTS.md): global memory policy35.817%,48/48 wins,kept5000;14.697s current charge/32.008s credit,61.844s bootstrap unrepaid. Packaged SQLite process loop6.754–9.213%,0/3keeps;30000 future pairs native;248.446–251.041s charge/21.673–28.905s credit. CPython accounting12.6–15.8%,0/3keeps;3072 future jobs native. Private inner-helper process selection andbroad profitable deployment remain open.

**Latest application proposal:** [32scan/100lookup SQLite](../eval/sqlite-scan-heavy-agent-20261019/analysis.md): counted pair passes,8 CLI descendants/800 compiled mmap calls;46 native-default compatibility rows match after one failed auxiliary guest. Three primary pairs running;no price gain/keep claimed yet. Whole prefix779.467s charged before prices;10000futurepairs/copy fixed,0newtargets/names.

**Costs and limits:** [U broad cost study](../eval/overhead/scale-analysis.md):196/266 frozen,208/274 current body comparisons;binding unmeasured. [Matched mprotect path](../eval/mprotect-path-cost-20261019/analysis.md):6KVM/14.746M timed calls;unchanged/native1.068–1.177× unlocked,1.024–1.142× locked across3 copies;noop1.014–1.028×. Policy0.416–0.428× unlocked isintentional VMA work reduction,not application/binding gain. Accounting batch/native0.422–0.438× versus unchanged1.443–1.477× inordinary syscall loops;API0.500–0.559ms,not application/binding gain. API memory1.403–6.532ms;isolated binding/pause andprivate helper process selection remain open. [Earlier per-process SQLite](../eval/sqlite-agent-loop/analysis.md):scan5.710–6.927%,lookup24.52–25.03×;all4 trials reject atfixed256 horizon;separate e927 image.


Disk: P9 cache 190/200 GB, collector active; two newest full raw corpora retained. Superseded [full raw](open-image/wk-open-image-20261018T152115Z/raw-retirement.csv) retired 811,028,480 allocated path bytes after pushed extracts/all20,965 verdict checks; [completed build](open-image/wk-open-image-20261019T033119Z/build-retirement.csv) retired 831,987,712. Finished [Git build](../eval/git-mmap-agent-20261019/build-retirement.csv) retired 370667520 allocated path bytes after exact consumed/derived archive checks; Git [raw retired](../eval/git-mmap-agent-20261019/raw-retirement.csv) 153,071,616 allocated path bytes after 43 exact pushed analysis/CSV readbacks; retirement receipt queued for next publication. Only active census build remains <3 GB; canonical assets borrowed.
