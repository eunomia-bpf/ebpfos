# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,098/20,965 functions linked in place.** ≥227 witnessed at real entry across waves. Cost: 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 289/827 | ≥73 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |
| VFS core fs/*.c | 186/1,684 | ≥24 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained |
| BusyBox paths | 157/1,012 | ≥135 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,518 +580 distinct scoped lane names;scheduler +17 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,518,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

[Round delta](../../docs/history/wk-runs/wk-round-20261018T062515Z/analysis.md):**+6 linked/+10 witnesses** (3,092→3,098). First7,680 matched:compiled4414→4507,own2153→2255;117gains/15losses. [Every loss/owner](../../docs/history/wk-runs/wk-round-20261018T062515Z/regressions.csv);5 recovered in scoped variants.

Open-boundary whole image: **2,316 own admitted /4,713 compiled /8,064 completed of20,965**;12,901 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261018T032107Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census. Real helpers and checked native calls are retained; no placeholder bodies. P9 caches and the sole frozen e98 census continue; coverage epochs stay twice daily.

Cause snapshot: **7,744 measured** ([all normalized causes](../../docs/history/wk-runs/wk-round-20261018T062515Z/cause-snapshot.csv)).

| Normalized first cause | Functions | Owner |
|---|---:|---|
| native-boundary: outside original function lacks a checked native binding | 1646 | P |
| native-boundary: source ABI differs from matching-image FUNC_PROTO | 1017 | P |
| kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 429 | U |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 410 | V |
| ownership: # must be referenced or trusted | 337 | U |

| Additional visible class | Functions | Owner |
|---|---:|---|
| Inline assembly (sum; individual causes in CSV) | 47 | P/U/V |
| Unimplemented opcode | 0 | U |
| Dependency not compiled | 0 | P/U/V/SC |

[Live cause ranks](open-image/wk-open-image-20261018T032107Z/frontier-analysis.md); [missing native targets by blocked roots](../../docs/history/wk-runs/wk-round-20261018T062515Z/missing-native-targets.csv). Checked-boundary omissions are not uncompiled-callee evidence.

unverified: hint-able 1,004 / not hint-able 1,284 / unknown 109; hint ceiling 1,004 additional (conditional upper bound; later stops censored; 8,064/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261018T032107Z-hint-triage/analysis.md).

[New entry scope](entry-arrivals/analysis.md): **+1 linked,0 witnesses**;6 source admissions/2 emitted/2 own-body admissions/1 complete entry load. Three KVM arms,10 entry-byte checks,0 controller errors. Four missing entry sites;one real helper rejects trusted NULL arg4 at PC33. Cost/benefit unmeasured;26 tables replay after retirement.

Retained strict cuts (different contexts): scheduler **814 compiled/366 own/82 closed**,21 logic gains/1 loss,0 wrapper gains ([kinds](scheduler-bulk-bindings/analysis.md)); [compiled/unlinked causes and owners](scheduler-bulk-bindings/gap/analysis.md). VFS once: **1,518/258/94** ([counts](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md)). BusyBox: **931/185/19 of1,012**,goal810 closed;13 newly admitted,2 advanced(kernel-globals),16 regressed;overlapping blockers do_no_restart_syscall975,console/semaphore965 ([cut](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md)). Current matched360:4 new,0 regressed,75 stop changes;causal advances unmeasured across recipes.

Usefulness on linked components: [memory-policy loop](../eval/crypto-agent-loop/analysis.md),984 libsodium jobs:36.5%/40.8% faster than matched native,2 keeps/2 locked-case rejections;guest qualification paid,end-to-end payback unproved. [Per-process specialization](../eval/mmap-offset-specialization/analysis.md),600 SQLite jobs:1.1% faster forward/1.7% slower reverse;**no repeatable gain**. [Accounting](../eval/accounting-agent-loop/analysis.md) and[pipe/exec](../eval/pipe-exec-global/analysis.md):4 rejections each;accounting1.1–2.5% slower,pipe0compiled hits. No scheduler usefulness claim.

Costs/switching: [unchanged global dup3](../eval/dup3-direct-costs/analysis.md)1.022–1.111×native;select/restore API1.223/105.835ms;graphs retained. [Peer disruption](../eval/dup3-switch-disruption/analysis.md):32 transitions,maximum three-peer interval during API1.225ms. Isolated pause/binding cost unmeasured. [Per-process policy](../rt-live/personality-analysis.md):15 exports/two groups;[conflicting policies](../rt-live/policy-conflict/analysis.md)5.58%/6.35% pair benefit. **PoC8 stopped/unaccepted** ([gaps](../eval/agent-evolution/acceptance/analysis.md)).

Disk: [67,559,424 allocated bytes removed](entry-arrivals/retirement.csv) after pushed analysis/CSVs;26 current/26 older tables replayed. [One WK tree923MB;cache189.99/200GB](entry-arrivals/disk-readback.csv),collector active. Latest two scoped raw payloads retained;older consumed ZIPs kept. Canonical inputs and inherited subprogram cap2048 versus upstream256 unchanged.
