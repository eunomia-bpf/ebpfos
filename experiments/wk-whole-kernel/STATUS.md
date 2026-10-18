# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,526/20,965 functions linked in place.** ≥260 witnessed at real entry across waves. Cost: PID getter 1.440–1.461× ordinary kernel-call loop; fsync task-view 1.049× syscall window (tmpfs); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): 587 entry checks (argument-zero 214), 223 runtime refusals; **337 missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): 7 have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.

Context tightening: **46 historical linked names withheld pending fresh body/entry readmission** ([source receipts](linked-coverage/context-receipts-withheld.csv));this is an eligibility withdrawal,not 46 newly observed verifier rejections.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 296/827 | ≥73 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | 206/1,684 | ≥29 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | 160/1,012 | ≥134 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,481 +1045 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,481,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Open-boundary whole image: **4,672 own admitted /11,247 compiled /20,965 completed of20,965**;0 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261018T152115Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

Current emitted closure: [14,464-name prefix](../../docs/history/wk-runs/wk-current-closures-20261018T2032Z/analysis.md) establishes1,333 (1,331 exact-receipt reuse/2fresh);1,329 older positives retained plus the same4 earlier new names. 171 global graphs/1,162 singleton extents/24 real helper instances independently checked;source equivalence unproved.

unverified: hint-able 2,860 / not hint-able 3,304 / unknown 411; hint ceiling 2,860 additional (conditional upper bound; later stops censored; 20,965/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261018T152115Z-hint-triage/analysis.md).

[P9 matched prefix](../../docs/history/wk-runs/wk-current-closures-20261018T2032Z/comparison-counts.csv):14,464 common;compiled8,286→8,301,own3,551→3,605,complete3,500→3,555. **54own/55load gains,0losses**;139own/140load cause changes,120PC changes. Scheduler +7logic/0wrappers. 50 own-positive/helper-refused roots stay explicit;recipes differ,not isolated rule effects.



[Completed census](../../docs/history/wk-runs/wk-final-20261018T115713Z/analysis.md): **20,965 measured;11,187 compiled;4,573 own admitted;4,494 complete loads.** [Exact-artifact closure audit](../../docs/history/wk-runs/wk-emitted-closures-20261018T1733Z/analysis.md): **≥1,581 emitted closures** (1,481 prior +100 additional graphs/23 real global helpers);19,384 without established closure. Same L1 image,4CPU/4GiB;inherited2,048-subprogram cap versus upstream256,unchanged1M instruction budget. No new linked-artifact orsource-equivalence credit;all46 additional unlinked names retain shared entry refusals. [Largest structural stop](../../docs/history/wk-runs/wk-closure-causes-20261018T1800Z/analysis.md):2,442 exception-entry declarations (147 BusyBox);root fault reachability unproved.

[Compiled but unlinked](../../docs/history/wk-runs/wk-link-frontier-20261018T1435Z/analysis.md):8,085 whole-image/373 scheduler in the frozen comparison. All1,433 complete-object roots have recorded entry refusals;contracts,core-text eligibility,return ABI andentry-site gaps lead. [Source-only dependency ranking](../../docs/history/wk-runs/wk-source-dependencies-20261018T1400Z/analysis.md):5,160 compiled roots reach uncompiled originals;leader queued_spin_lock_slowpath reaches4,741 compiled/562 BusyBox roots. This is planning evidence,not actual lowered-object failures. [U frozen scheduler gap](../u-imports/scalar-observations-20261018/scheduler-classes.csv):373 compiled/unlinked;90 native-pointee stops(V),79 admitted/no checked entry(RT),33 trust/reference stops(U). Scalar-read rule advances4/admits0/loses0 across173 class roots;no isolated whole-image gain.

[Normalized first causes](../../docs/history/wk-runs/wk-current-closures-20261018T2032Z/older-complete-causes.csv),16,471 complete-object failures:

| Cause | Functions | Owner |
|---|---:|---|
| Missing checked outside-original binding | 5483 | P |
| Source/native FUNC_PROTO ABI mismatch | 2296 | P |
| Live allocation lacks kernel storage | 1603 | U |
| Native pointee restriction | 1111 | V |
| Reference/trust obligation | 940 | U |
| Inline asm: typed pointer exchange storage | 32 | V |
| Unimplemented opcode | 4 | U |
| Dependency not compiled | 0 | P/U/V/SC |

Dependency-not-compiled is0 **in this open-boundary recipe**. Assembly has76 total first stops across its normalized mechanisms;the table shows the largest. The current-prefix emitted audit has150 missing-body first stops:__outb8,native_cpuid7,then MSR/APIC/timekeeping6each. Later stops are censored;[actual ranking](../../docs/history/wk-runs/wk-current-closures-20261018T2032Z/missing-body-first-stops.csv). [Missing native targets](../../docs/history/wk-runs/wk-final-20261018T115713Z/missing-native-targets.csv) and[source uncompiled-callee ranking](../../docs/history/wk-runs/wk-source-dependencies-20261018T1400Z/analysis.md) retain their separate meanings.

**BusyBox:** completed census765 compiled/184 own/182 complete loads of1,012;≥13 emitted closures. [Leading first stops](../../docs/history/wk-runs/wk-call-free-closures-20261018T1536Z/busybox-first-stops.csv):145 trust,132 binding,52 storage. Prior different-recipe declared-native cut19 closures;80% target810 remains unmet. Matched prefix909 BusyBox names:6new own/6load admissions,0regressions;admitted past ABI3/trust2/storage1 stops. 26cause/10position changes;other ordered advancement unproved,suffix pending.

**Agent evolution:** [two-round loop](../eval/agent-evolution-memory-20261018/analysis.md),8KVM/42,080 real libsodium client jobs. Hook-free VMA predicate:35.817% lower full-job wall vs native/unchanged,48/48 wins;profile-derived cap64 kept for5,000 actual jobs (all retain33 VMAs;native31). Cap128 first gains36.586% butrolls back(payback). Incremental preparation/qualification14.697s vs32.008s projected;61.844s cumulative bootstrap unamortized. Global/explicit-unlock scope. [Real caller composition](../eval/agent-evolution-memory-20261018/callers/analysis.md):2new linked/witnessed names,27,806 compiled calls,5native-equal outputs. [2extra KVM](../eval/agent-evolution-memory-20261018/resource-control/analysis.md):admitted unbounded policy hitsENOMEM;cap64 completes65,658 protection pairs at unchanged default map limit. Broader PoC8 remains unaccepted:per-process helper selection,ordinary-call price andisolated pause open. [File costs](../eval/task-select-timing/analysis.md) retain280ns cold span/51.306µs API,fsync1.049×native;not binding price.

Disk:64%;cache189.983/200GB,collector active. Pushed entry build retired75,157,504 allocated path bytes;older inactive cost raw retired33,419,264 after33 pushed analysis/CSV checks. One owned build:active census<1GB;caller composition retired25837568 allocated path bytes after push,16 tables replay after removal. Study build/10 duplicate view directories retired722,161,664 allocated path bytes after87 pushed analysis/CSV checks;56 tables replay after removal. Two active full corpora/latest scoped inputs retained;canonical inputs borrowed. One WK publication per30minutes.
