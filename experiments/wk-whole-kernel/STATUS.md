# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,247/20,965 functions linked in place.** ≥232 witnessed at real entry across waves. Cost: 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 291/827 | ≥74 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |
| VFS core fs/*.c | 186/1,684 | ≥24 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained |
| BusyBox paths | 162/1,012 | ≥137 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,518 +729 distinct scoped lane names;scheduler +19 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,518,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

[Round delta](../../docs/history/wk-runs/wk-round-20261018T082825Z/analysis.md):**+7 linked/+0 witnesses** (3,240→3,247). First12,480 matched:compiled6928→7021,own3098→3229;148gains/17losses. [Every loss/owner](../../docs/history/wk-runs/wk-round-20261018T082825Z/regressions.csv);14 recovered in scoped variants.

[Reserved-entry intake](entry-reserved-source/analysis.md):48 source-complete non-forwarders;7 linked together(4constant returns/3access checks),0new witnesses. 32cold refusals+9target-registration refusals;64actual load logs/70entry-word checks;3KVM boots.

[Atomic follow-up](local-atomic-followup/analysis.md):21 later authority refusals+3controls;3 own/full gains,0losses,44 P9 reuses/4fresh loads;perf_swevent_event +1 checked link/0hits. rb_commit advances to non-writable destination atPC162.

Open-boundary whole image: **3,278 own admitted /7,182 compiled /12,864 completed of20,965**;8,101 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261018T032107Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census. Real helpers and checked native calls are retained; no placeholder bodies. P9 caches and the sole frozen e98 census continue; coverage epochs stay twice daily.

Cause snapshot: **12,480 measured** ([all normalized causes](../../docs/history/wk-runs/wk-round-20261018T082825Z/cause-snapshot.csv)).

| Normalized first cause | Functions | Owner |
|---|---:|---|
| native-boundary: outside original function lacks a checked native binding | 3141 | P |
| native-boundary: source ABI differs from matching-image FUNC_PROTO | 1302 | P |
| kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 788 | U |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 753 | V |
| ownership: # must be referenced or trusted | 487 | U |

| Additional visible class | Functions | Owner |
|---|---:|---|
| inline asm | 65 | P/U/V/SC |
| unimplemented opcode | 0 | P/U/V/SC |
| dependency not compiled | 0 | P/U/V/SC |

[Live cause ranks](open-image/wk-open-image-20261018T032107Z/frontier-analysis.md);[missing native targets by refused roots](../../docs/history/wk-runs/wk-round-20261018T082825Z/missing-native-targets.csv). Checked-boundary omissions are not [uncompiled-callee evidence](../../docs/history/wk-runs/wk-round-20261018T082825Z/uncompiled-callees.csv).

unverified: hint-able 1,605 / not hint-able 2,094 / unknown 205; hint ceiling 1,605 additional (conditional upper bound; later stops censored; 12,864/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261018T032107Z-hint-triage/analysis.md).

[Helper-isolated exit costs](../eval/helper-exit-costs/analysis.md):23,680 checked jobs/6 successful KVM boots;20 roots admit/release,0new names. Requester RSS26.24→2.49MB. BusyBox active/native-only **1.249–1.447×→1.002–1.077×**;helper copy/neighbor1.012–1.031×. Independent-guest histories remain;raw exits noisy. Select/restore API8.495/9.125µs,not pause/binding cost. [Prior loaded-floor evidence](../eval/exit-costs/analysis.md);initial socket boot retained as failure.

Retained strict cuts (different contexts): scheduler **814 compiled/366 own/82 closed**,21 logic gains/1 loss,0 wrapper gains ([kinds](scheduler-bulk-bindings/analysis.md)); [compiled/unlinked causes and owners](scheduler-bulk-bindings/gap/analysis.md). VFS once: **1,518/258/94** ([counts](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md)). BusyBox: **931/185/19 of1,012**,goal810 closed;13 newly admitted,2 advanced(kernel-globals),16 regressed;overlapping blockers do_no_restart_syscall975,console/semaphore965 ([cut](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md)). BusyBox since prior checkpoint:448 common,0 new admissions,advanced0(by class:none),0 regressed;145 first measurements/16 admitted.

Usefulness on linked components: [memory-policy loop](../eval/crypto-agent-loop/analysis.md),984 libsodium jobs:36.5%/40.8% faster,2 keeps/2 locked rejections;end-to-end payback unproved. [File-helper loop](../eval/open-flags-agent/analysis.md),492 BusyBox tar jobs/276 timed target calls:2 rejections,proposal12.5%/28.9% slower than native neighbors;all200 future jobs native. [Per-process specialization](../eval/mmap-offset-specialization/analysis.md),600 SQLite jobs:1.1% faster/1.7% slower,no repeatable gain. [Accounting](../eval/accounting-agent-loop/analysis.md)/[pipe-exec](../eval/pipe-exec-global/analysis.md):4 rejections each;pipe0hits. No scheduler usefulness claim.

Costs/switching: [unchanged global dup3](../eval/dup3-direct-costs/analysis.md)1.022–1.111×native;select/restore API1.223/105.835ms;graphs retained. [Peer disruption](../eval/dup3-switch-disruption/analysis.md):32 transitions,maximum three-peer interval during API1.225ms. Isolated pause/binding cost unmeasured. [Per-process policy](../rt-live/personality-analysis.md):15 exports/two groups;[conflicting policies](../rt-live/policy-conflict/analysis.md)5.58%/6.35% pair benefit. **PoC8 stopped/unaccepted** ([gaps](../eval/agent-evolution/acceptance/analysis.md)).

Disk: [234,733,568 allocated bytes removed](entry-reserved-source/retirement.csv) after pushed analysis/CSVs;20 tables/12controls replay after deletion. [One WK tree780MB;cache190/200GB](entry-reserved-source/disk-readback.csv),collector active. Latest two full scoped raw payloads retained;older raw compressed. Canonical inputs and inherited subprogram cap2048 versus upstream256 unchanged.
