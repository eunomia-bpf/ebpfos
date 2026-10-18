# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,568/20,965 functions linked in place.** ≥271 witnessed at real entry across waves. Cost: PID getter 1.440–1.461× ordinary kernel-call loop; fsync task-view 1.049× syscall window (tmpfs); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): 587 entry checks (argument-zero 214), 223 runtime refusals; **337 missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): 7 have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 299/827 | ≥74 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | 205/1,684 | ≥28 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | 170/1,012 | ≥144 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,518 +1050 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,518,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Open-boundary whole image: **3,810 own admitted /8,888 compiled /15,488 completed of20,965**;5,477 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261018T152115Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

Current emitted closure: [14,464-name prefix](../../docs/history/wk-runs/wk-current-closures-20261018T2032Z/analysis.md) establishes1,333 (1,331 exact-receipt reuse/2fresh);1,329 older positives retained plus the same4 earlier new names. 171 global graphs/1,162 singleton extents/24 real helper instances independently checked;source equivalence unproved.

unverified: hint-able 2,200 / not hint-able 2,526 / unknown 352; hint ceiling 2,200 additional (conditional upper bound; later stops censored; 15,488/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261018T152115Z-hint-triage/analysis.md).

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

**Usefulness/costs:** [fresh six-file-body run](../eval/task-select-timing/analysis.md):4KVM boots/1,152 selected-peer jobs/206,424 compiled calls/0peer hits. Retained-view kernel span280ns median/p95 420ns (8samples),separate clock-pair65ns;API51.306µs. Instrumented cold span,not global pause/binding price. Priced tmpfs fsync1.049×native window;record job1.040×,no speedup. Same CLOCK_MONOTONIC throughout;native shams/tails retained. [Earlier resident proposal](../eval/framework-task-resident-evolution/analysis.md) rejected15.9% slower work;100future jobs stayed native. [Memory](../eval/framework-evolution/analysis.md),[accounting](../eval/accounting-agent-loop/analysis.md),[pipe/exec](../eval/pipe-exec-global/analysis.md) keep their cost/drift/zero-hit limits. **PoC8 restarted Oct18 21:26–Oct19 03:26 UTC for a hook-free agent-evolution/application-benefit trial;unaccepted.** Prior cost run adds0 linked names/keeps.

Disk:63%;cache190/200GB,collector active. [Latest cost retirement](../eval/task-select-timing/retirement.csv):older inactive raw4,280files/45,043,712 allocated file-path bytes after pushed analysis/CSV checks. [Prior retirement](../../docs/history/wk-runs/wk-closure-completion-20261018T1940Z/retirement-readback.csv):9older paths/64,839,680 path bytes. Cost build retired29,884,416 path bytes after push;20tables replayed. Two owned builds:active census<1GB+85MB entry check,compressed input readback complete;entry build retires after push. Two active full corpora/two latest cost payloads retained;canonical inputs borrowed. One WK publication per30minutes.
