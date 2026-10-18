# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,460/20,965 functions linked in place.** ≥263 witnessed at real entry across waves. Cost: PID getter 1.440–1.461× ordinary kernel-call loop; fsync task-view 1.033× syscall window (tmpfs); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): 670 entry checks (argument-zero 217), 229 runtime refusals; **337 missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): 7 have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 299/827 | ≥74 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | 198/1,684 | ≥27 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | 168/1,012 | ≥143 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,518 +942 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,518,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

Open-boundary whole image: **2,455 own admitted /5,010 compiled /8,512 completed of20,965**;12,453 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261018T152115Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

unverified: hint-able 1,062 / not hint-able 1,372 / unknown 121; hint ceiling 1,062 additional (conditional upper bound; later stops censored; 8,512/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261018T152115Z-hint-triage/analysis.md).

[P9 matched prefix](../../docs/history/wk-runs/wk-partial-comparison-20261018T1701Z/analysis.md): 5,568 common functions; compiled 3,325→3,335, own 1,745→1,768, complete loads 1,730→1,753. **23 gains /0 losses**. Four newest gains already linked; [printk entry replay](../../docs/history/wk-runs/wk-printk-entry-check-20261018T1705Z/analysis.md) emits via register ABI, then fails the unchanged 8,193-jump limit; zero new links. Suffix pending; no isolated-rule attribution.



[Completed census](../../docs/history/wk-runs/wk-final-20261018T115713Z/analysis.md): **20,965 measured;11,187 compiled;4,573 own admitted;4,494 complete loads.** [Exact-artifact closure audit](../../docs/history/wk-runs/wk-emitted-closures-20261018T1733Z/analysis.md): **≥1,581 emitted closures** (1,481 prior +100 additional graphs/23 real global helpers);19,384 without established closure. Same L1 image,4CPU/4GiB;inherited2,048-subprogram cap versus upstream256,unchanged1M instruction budget. No new linked-artifact orsource-equivalence credit;all46 additional unlinked names retain shared entry refusals.

[Compiled but unlinked](../../docs/history/wk-runs/wk-link-frontier-20261018T1435Z/analysis.md):8,085 whole-image/373 scheduler in the frozen comparison. All1,433 complete-object roots have recorded entry refusals;contracts,core-text eligibility,return ABI andentry-site gaps lead. [Source-only dependency ranking](../../docs/history/wk-runs/wk-source-dependencies-20261018T1400Z/analysis.md):5,160 compiled roots reach uncompiled originals;leader queued_spin_lock_slowpath reaches4,741 compiled/562 BusyBox roots. This is planning evidence,not actual lowered-object failures.

[Normalized first causes](../../docs/history/wk-runs/wk-final-20261018T115713Z/cause-snapshot.csv),16,471 complete-object failures:

| Cause | Functions | Owner |
|---|---:|---|
| Missing checked outside-original binding | 5483 | P |
| Source/native FUNC_PROTO ABI mismatch | 2296 | P |
| Live allocation lacks kernel storage | 1603 | U |
| Native pointee restriction | 1111 | V |
| Reference/trust obligation | 940 | U |
| Inline assembly (overlapping breakdown) | 76 | P/U/V/SC |
| Unimplemented opcode | 0 | P/U/V/SC |
| Dependency not compiled | 0 | P/U/V/SC |

Dependency-not-compiled is0 **in this open-boundary recipe**. The separate emitted-closure audit encounters193 missing-body first stops;__outb blocks17,then __rdmsr/native_cpuid/APIC-read7each. Later stops are censored;[actual ranking](../../docs/history/wk-runs/wk-emitted-closures-20261018T1733Z/missing-body-first-stops.csv). [Missing native targets](../../docs/history/wk-runs/wk-final-20261018T115713Z/missing-native-targets.csv) and[source uncompiled-callee ranking](../../docs/history/wk-runs/wk-source-dependencies-20261018T1400Z/analysis.md) retain their separate meanings.

**BusyBox:** completed census765 compiled/184 own/182 complete loads of1,012;≥13 emitted closures. [Leading first stops](../../docs/history/wk-runs/wk-call-free-closures-20261018T1536Z/busybox-first-stops.csv):145 trust,132 binding,52 storage. Prior different-recipe declared-native cut19 closures;80% target810 remains unmet. Matched prefix284 BusyBox names:6 newly admitted/0 regressed;18 first-stop cause changes,3 position changes. Ordered advancement unproved;the suffix is pending.

**Usefulness/costs:** [six selected file bodies](../eval/task-file-success-costs/analysis.md),4primary KVM boots/960 selected-peer jobs/172,020 compiled calls/0peer hits. tmpfs fsync1.033×native syscall window;record job1.132×,no speedup. Retained-view selection58.526µs API median;isolated pause/binding-only price unmeasured. [Earlier resident proposal](../eval/framework-task-resident-evolution/analysis.md) rejected15.9% slower work;100future jobs stayed native. Earlier [memory](../eval/framework-evolution/analysis.md),[accounting](../eval/accounting-agent-loop/analysis.md) and[pipe/exec](../eval/pipe-exec-global/analysis.md) results retain their cost/drift andzero-hit limits. **PoC8 timebox closed/unaccepted;no new keep orheadline gain.**

Disk: [38,973,440 older raw allocated file-path bytes retired](../../docs/history/wk-runs/wk-raw-retirement-20261018T174929Z/analysis.md) after35 pushed analysis/CSV readbacks;[prior retirements](../eval/task-file-success-costs/analysis.md). Active census/comparison andtwo newest cost payloads retained. The16MB refused-entry build retires after push;compressed inputs read back. Disk63%;cache190/200GB,collector active. One WK publication per30minutes.
