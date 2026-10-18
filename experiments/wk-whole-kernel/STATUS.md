# In-place coverage, call cost and agent evolution

<!-- WK REAL ENTRY -->

**Whole image: 3,293/20,965 functions linked in place.** ≥237 witnessed at real entry across waves. Cost: PID getter 1.440–1.461× ordinary kernel-call loop; binding unmeasured; 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained; munmap 1.042× syscall via named link; binding unmeasured.

Secondary cuts (intersections of the whole-image union):

| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| Target kernel/sched | 296/827 | ≥74 witnessed (any wave) | 2 measured syscalls: 0.99–2.26× (priority_max unstable); binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |
| VFS core fs/*.c | 186/1,684 | ≥24 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; dup3 task-view 1.04–1.73× syscall (file/pipe); binding unmeasured; dup3 global-direct 1.02–1.11× syscall (file/pipe); binding unmeasured; old graphs retained |
| BusyBox paths | 163/1,012 | ≥139 witnessed (any wave) | prctl 1.02–1.04× syscall; binding unmeasured; getrusage 2.01–2.06× (changed 1.01–1.07×) syscall; binding unmeasured |

[One named union](linked-coverage/analysis.md):RT2,518 +775 distinct scoped lane names;scheduler +24 logic/0 trace wrappers. Sources/images remain scoped;largest common cohort RT2,518,not the union. Compiled witnesses stay source scoped;instrumented spans are not binding cost.
<!-- END WK REAL ENTRY -->

[Round delta](../../docs/history/wk-runs/wk-round-20261018T111300Z/analysis.md):**+0 linked/+0 witnesses** (3,293→3,293). First18,816 matched:compiled10089→10182,own4069→4253;212gains/28losses. [Every loss/owner](../../docs/history/wk-runs/wk-round-20261018T111300Z/regressions.csv);14 recovered in scoped variants.

[Reserved-entry intake](entry-reserved-source/analysis.md):48 source-complete non-forwarders;7 linked together(4constant returns/3access checks),0new witnesses. 32cold refusals+9target-registration refusals;64actual load logs/70entry-word checks;3KVM boots.

[Atomic follow-up](local-atomic-followup/analysis.md):21 later authority refusals+3controls;3 own/full gains,0losses,44 P9 reuses/4fresh loads;perf_swevent_event +1 checked link/0hits. rb_commit advances to non-writable destination atPC162.

Open-boundary whole image: **4,286 own admitted /10,318 compiled /19,136 completed of20,965**;1,829 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261018T032107Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

All-eBPF closure-complete: **unmeasured** in this open-boundary census. Real helpers and checked native calls are retained; no placeholder bodies. P9 caches and the sole frozen e98 census continue; coverage epochs stay twice daily.

Cause snapshot: **18,816 measured** ([all normalized causes](../../docs/history/wk-runs/wk-round-20261018T111300Z/cause-snapshot.csv)).

| Normalized first cause | Functions | Owner |
|---|---:|---|
| native-boundary: outside original function lacks a checked native binding | 4852 | P |
| native-boundary: source ABI differs from matching-image FUNC_PROTO | 1879 | P |
| kernel-globals: LLVM ERROR: live Linux allocation lacks real kernel storage | 1545 | U |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 1035 | V |
| ownership: # must be referenced or trusted | 860 | U |

| Additional visible class | Functions | Owner |
|---|---:|---|
| inline asm | 74 | P/U/V/SC |
| unimplemented opcode | 0 | P/U/V/SC |
| dependency not compiled | 0 | P/U/V/SC |

[Live cause ranks](open-image/wk-open-image-20261018T032107Z/frontier-analysis.md);[missing native targets by refused roots](../../docs/history/wk-runs/wk-round-20261018T111300Z/missing-native-targets.csv). Checked-boundary omissions are not [uncompiled-callee evidence](../../docs/history/wk-runs/wk-round-20261018T111300Z/uncompiled-callees.csv).

unverified: hint-able 2,631 / not hint-able 2,998 / unknown 383; hint ceiling 2,631 additional (conditional upper bound; later stops censored; 19,072/20,965 measured). [Classification](../../docs/history/wk-runs/wk-open-image-20261018T032107Z-hint-triage/analysis.md).

[Shared runtime measurement](../eval/framework-measurement/analysis.md):tools/rt.py measure build/run/report;byte-identical relocated client,29 host controls,17 tables replay. Two four-guest PID studies:probe-free **1.440–1.461× native**,3.101–3.382ns;240actual caller JITs/163,840 separately counted compiled calls each,0new names inrepeat. Latest warm link/restore API5.109/36.075ms,not isolated pause. [Application control](../eval/named-measure/analysis.md):munmap1.042×syscall/1.047×libsodium.

Retained strict cuts (different contexts): scheduler **814 compiled/366 own/82 closed**,21 logic gains/1 loss,0 wrapper gains ([kinds](scheduler-bulk-bindings/analysis.md)); [compiled/unlinked causes and owners](scheduler-bulk-bindings/gap/analysis.md);[latest scoped join](../u-imports/opaque-storage-20261018/scheduler-gap-recent-classes.csv):native pointee89(V),admitted/no-link82(RT),trust32(U). VFS once: **1,518/258/94** ([counts](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md)). BusyBox: **931/185/19 of1,012**,goal810 closed;13 newly admitted,2 advanced(kernel-globals),16 regressed;overlapping blockers do_no_restart_syscall975,console/semaphore965 ([cut](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md)). BusyBox since prior checkpoint:951 common,0 new admissions,advanced0(by class:none),0 regressed;39 first measurements/6 admitted.

Usefulness on linked components: [shared task evolution](../eval/framework-task-evolution/analysis.md):2,400 jobs/8M mmap pairs,401,880 compiled calls on80selected jobs,0peer/native hits;SQLite2.0% slower inner/4.1% slower RPC,0keeps/100future jobs native,0headline gain. [shared named evolution](../eval/framework-evolution/analysis.md),1,440 checked libsodium jobs:39.4% less unlocked inner time/35.8% less whole-job time;0keeps/1 priced rejection,0.639s credit below17.925s known cost;100actual future jobs native,0headline gain. [Earlier cost-aware memory loop](../eval/crypto-cost-aware/analysis.md),984 libsodium jobs:38.4%/36.2% faster unlocked;**0keeps/4rejections**,100-job credit0.725/0.703s below11.754/11.254s known loop cost;400future jobs native. [Earlier loop](../eval/crypto-agent-loop/analysis.md):2keeps/2rejections under qualification-only costs. [File](../eval/open-flags-agent/analysis.md),492tar jobs:2rejections,12.5%/28.9% slower. [Per-process specialization](../eval/mmap-offset-specialization/analysis.md),600SQLite jobs:1.1% faster/1.7% slower,no repeatable gain. [Accounting](../eval/accounting-agent-loop/analysis.md)/[pipe-exec](../eval/pipe-exec-global/analysis.md):4rejections each;pipe0hits.

Costs/switching: [unchanged global dup3](../eval/dup3-direct-costs/analysis.md)1.022–1.111×native;select/restore API1.223/105.835ms;graphs retained. [Peer disruption](../eval/dup3-switch-disruption/analysis.md):32 transitions,maximum three-peer interval during API1.225ms. Isolated pause/binding cost unmeasured. [Per-process policy](../rt-live/personality-analysis.md):15 exports/two groups;[conflicting policies](../rt-live/policy-conflict/analysis.md)5.58%/6.35% pair benefit. **PoC8 stopped/unaccepted** ([gaps](../eval/agent-evolution/acceptance/analysis.md)).

Disk: [55,119,872 more allocated bytes removed](../eval/framework-evolution/retirement.csv) after pushd1e8e1f97;21 primary tables replay after deletion. One active WK census build under1GB;cache190/200GB,collector active. Latest two full scoped payloads:framework measurement/framework evolution;older raw ZIP-only. Canonical inputs andinherited2048-subprogram cap unchanged.
