# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,240/20,965 functions linked in place.** ≥232 witnessed at real entry across waves. Cost: 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 291/827 | ≥74 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |
| VFS core fs/*.c | 186/1,684 | ≥24 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained |
| BusyBox paths | 162/1,012 | ≥137 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,518 +722 distinct scoped lane names;scheduler +19 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,518,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

[Round delta](../../docs/history/wk-runs/wk-round-20261018T081138Z/analysis.md):**-47 linked/+1 witnesses** (3,287→3,240). First11,840 matched:compiled6508→6601,own2972→3097;142gains/17losses. [Every loss/owner](../../docs/history/wk-runs/wk-round-20261018T081138Z/regressions.csv);14 recovered in scoped variants.

[Atomic follow-up](local-atomic-followup/analysis.md):21 later authority refusals+3controls;3 own/full gains,0losses,44 P9 reuses/4fresh loads;perf_swevent_event +1 checked link/0hits. rb_commit advances to non-writable destination atPC162.

Open-boundary whole image: **3,113 own admitted /6,645 compiled /11,904 completed of20,965**;9,061 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261018T032107Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census. Real helpers and checked native calls are retained; no placeholder bodies. P9 caches and the sole frozen e98 census continue; coverage epochs stay twice daily.

Cause snapshot: **11,840 measured** ([all normalized causes](../../docs/history/wk-runs/wk-round-20261018T081138Z/cause-snapshot.csv)).

| Normalized first cause | Functions | Owner |
|---|---:|---|
| native-boundary: outside original function lacks a checked native binding | 3002 | P |
| native-boundary: source ABI differs from matching-image FUNC_PROTO | 1258 | P |
| kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 760 | U |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 665 | V |
| ownership: # must be referenced or trusted | 455 | U |

| Additional visible class | Functions | Owner |
|---|---:|---|
| inline asm | 64 | P/U/V/SC |
| unimplemented opcode | 0 | P/U/V/SC |
| dependency not compiled | 0 | P/U/V/SC |

[Live cause ranks](open-image/wk-open-image-20261018T032107Z/frontier-analysis.md);[missing native targets by refused roots](../../docs/history/wk-runs/wk-round-20261018T081138Z/missing-native-targets.csv). Checked-boundary omissions are not [uncompiled-callee evidence](../../docs/history/wk-runs/wk-round-20261018T081138Z/uncompiled-callees.csv).

unverified: hint-able 1,446 / not hint-able 1,881 / unknown 177; hint ceiling 1,446 additional (conditional upper bound; later stops censored; 11,840/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261018T032107Z-hint-triage/analysis.md).

[Helper-isolated exit costs](../eval/helper-exit-costs/analysis.md):23,680 checked jobs/6 successful KVM boots;20 roots admit/release,0new names. Requester RSS26.24→2.49MB. BusyBox active/native-only **1.249–1.447×→1.002–1.077×**;helper copy/neighbor1.012–1.031×. Independent-guest histories remain;raw exits noisy. Select/restore API8.495/9.125µs,not pause/binding cost. [Prior loaded-floor evidence](../eval/exit-costs/analysis.md);initial socket boot retained as failure.

Retained strict cuts (different contexts): scheduler **814 compiled/366 own/82 closed**,21 logic gains/1 loss,0 wrapper gains ([kinds](scheduler-bulk-bindings/analysis.md)); [compiled/unlinked causes and owners](scheduler-bulk-bindings/gap/analysis.md). VFS once: **1,518/258/94** ([counts](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md)). BusyBox: **931/185/19 of1,012**,goal810 closed;13 newly admitted,2 advanced(kernel-globals),16 regressed;overlapping blockers do_no_restart_syscall975,console/semaphore965 ([cut](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md)). BusyBox since prior checkpoint:389 common,0 new admissions,advanced0(by class:none),0 regressed;59 first measurements/11 admitted.

Usefulness on linked components: [memory-policy loop](../eval/crypto-agent-loop/analysis.md),984 libsodium jobs:36.5%/40.8% faster,2 keeps/2 locked rejections;end-to-end payback unproved. [File-helper loop](../eval/open-flags-agent/analysis.md),492 BusyBox tar jobs/276 timed target calls:2 rejections,proposal12.5%/28.9% slower than native neighbors;all200 future jobs native. [Per-process specialization](../eval/mmap-offset-specialization/analysis.md),600 SQLite jobs:1.1% faster/1.7% slower,no repeatable gain. [Accounting](../eval/accounting-agent-loop/analysis.md)/[pipe-exec](../eval/pipe-exec-global/analysis.md):4 rejections each;pipe0hits. No scheduler usefulness claim.

Costs/switching: [unchanged global dup3](../eval/dup3-direct-costs/analysis.md)1.022–1.111×native;select/restore API1.223/105.835ms;graphs retained. [Peer disruption](../eval/dup3-switch-disruption/analysis.md):32 transitions,maximum three-peer interval during API1.225ms. Isolated pause/binding cost unmeasured. [Per-process policy](../rt-live/personality-analysis.md):15 exports/two groups;[conflicting policies](../rt-live/policy-conflict/analysis.md)5.58%/6.35% pair benefit. **PoC8 stopped/unaccepted** ([gaps](../eval/agent-evolution/acceptance/analysis.md)).

Disk: [45,162,496 allocated bytes removed](../eval/open-flags-agent/retirement.csv) after pushed analysis/CSVs;27 current/24 older tables replayed,5 actual artifacts reconstruct after deletion. [Two WK trees893MB/1MB;cache190/200GB](../eval/open-flags-agent/disk-readback.csv),collector active. Latest two full scoped raw payloads retained;older raw compressed. Canonical inputs and inherited subprogram cap2048 versus upstream256 unchanged.
