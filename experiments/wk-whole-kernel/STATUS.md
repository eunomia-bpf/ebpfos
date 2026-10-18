# In-place coverage, call cost and agent evolution

Open-boundary whole image: **2,214 own admitted /4,309 compiled /7,168 completed of20,965**;13,797 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261018T152115Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

[P9 matched prefix](../../docs/history/wk-runs/wk-partial-comparison-20261018T1701Z/analysis.md): 5,568 common functions; compiled 3,325→3,335, own 1,745→1,768, complete loads 1,730→1,753. **23 gains /0 losses**. Four newest gains already linked; [printk entry replay](../../docs/history/wk-runs/wk-printk-entry-check-20261018T1705Z/analysis.md) emits via register ABI, then fails the unchanged 8,193-jump limit; zero new links. Suffix pending; no isolated-rule attribution.

<!-- WK REAL ENTRY -->

**Whole image: 3,447/20,965 functions linked in place.** ≥261 witnessed at real entry across waves. Cost: PID getter 1.440–1.461× ordinary kernel-call loop; fsync task-view 1.033× syscall window (tmpfs); binding unmeasured. [All scoped costs](linked-coverage/scopes.csv).

[Link-gap intake](../rt-live/link-gap-analysis.md): frozen 1,735 offers: 394 links, 709 entry checks (argument-zero 220), 338 missing native entries, 294 runtime refusals. [Current named join](linked-coverage/link-gap-classes.csv): 670 entry checks (argument-zero 217), 240 runtime refusals; **337 missing-native-entry functions counted separately**. [RT caller evidence](../rt-live/entry-contract-20261018-01-analysis.md): 7 have statically linked direct callers; inlined-body execution remains unestablished. Later links supersede frozen refusals.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 299/827 | ≥74 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured |
| VFS core fs/*.c | 198/1,684 | ≥27 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |
| BusyBox paths | 166/1,012 | ≥142 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,518 +929 distinct scoped lane names;scheduler +27 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,518,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

[Completed census](../../docs/history/wk-runs/wk-final-20261018T115713Z/analysis.md): **20,965 measured;11,187 compiled;4,573 own admitted;4,494 complete loads.** Real outlined callees andchecked native imports;no placeholders. [Combined exact-object audit](../../docs/history/wk-runs/wk-real-helper-closures-20261018T1640Z/analysis.md) establishes **≥1,481 compiled closures**: 1,472 singletons +9 roots with13 real globally admitted helpers;19,484 originals remain unassessed. This adds no linked-artifact closure orexecution credit. Same L1 image,4CPU/4GiB;inherited2,048-subprogram cap versus upstream256,unchanged1M instruction budget.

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

Dependency-not-compiled is0 **in this open-boundary recipe**,not a whole-closure result. [Missing native targets](../../docs/history/wk-runs/wk-final-20261018T115713Z/missing-native-targets.csv) and[source uncompiled-callee ranking](../../docs/history/wk-runs/wk-source-dependencies-20261018T1400Z/analysis.md) retain their separate meanings.

**BusyBox:** completed census765 compiled/184 own/182 complete loads of1,012;≥9 singleton closures. [Leading first stops](../../docs/history/wk-runs/wk-call-free-closures-20261018T1536Z/busybox-first-stops.csv):145 trust,132 binding,52 storage. Prior different-recipe declared-native cut19 closures;80% target810 remains unmet. Matched prefix284 BusyBox names:6 newly admitted/0 regressed;18 first-stop cause changes,3 position changes. Ordered advancement unproved;the suffix is pending.

**Usefulness/costs:** [six selected file bodies](../eval/task-file-success-costs/analysis.md),4primary KVM boots/960 selected-peer jobs/172,020 compiled calls/0peer hits. tmpfs fsync1.033×native syscall window;record job1.132×,no speedup. Retained-view selection58.526µs API median;isolated pause/binding-only price unmeasured. [Earlier resident proposal](../eval/framework-task-resident-evolution/analysis.md) rejected15.9% slower work;100future jobs stayed native. Earlier [memory](../eval/framework-evolution/analysis.md),[accounting](../eval/accounting-agent-loop/analysis.md) and[pipe/exec](../eval/pipe-exec-global/analysis.md) results retain their cost/drift andzero-hit limits. **PoC8 timebox closed/unaccepted;no new keep orheadline gain.**

Disk: [123,404,288 old raw allocated file-path bytes retired](../eval/task-file-success-costs/analysis.md),plus[published cost build12,201,984](../eval/task-file-success-costs/retirement.csv). Sole P9 census active;[earlier entry-check build10,452,992 bytes retired](../../docs/history/wk-runs/wk-prefix-entry-check-20261018T1555Z/retirement.csv);[six-name check build9,986,048 bytes retired](../../docs/history/wk-runs/wk-prefix-six-entry-check-20261018T1633Z/retirement.csv);printk check build retires after push. Cache190/200GB,collector active. One WK publication per30minutes.
