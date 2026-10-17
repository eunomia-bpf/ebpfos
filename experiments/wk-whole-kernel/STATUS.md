# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (largest coherent switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **255/827** | 66 fixed / 66 any phase | Unmeasured |
| VFS core fs/*.c | **13/1,684** | 12 fixed / 12 any phase | Unmeasured |
| Whole image (same scoped switch) | **358/20,965** | 154 fixed / 160 any phase | Unmeasured |
| BusyBox paths | **134/1,012** | 118 fixed / 124 any phase | Unmeasured |

Current aa83 image KVM replay;32 fixed jobs;70 spinlock observer recursion misses;0 new links;no per-call price. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Open-boundary whole image: **195 own admitted /379 compiled /448 completed of20,965**;20,517 pending. [Immediate RT list/CSV](open-image/wk-open-image-20261017T055349Z/analysis.md). Checked native callees;compiled closure/entry execution separate.

Target **kernel/sched (827 originals)**: last complete **814 compiled /310 own-body admitted /82 closure-complete**,compiler f976/image aeda. Current01061/aa83 refresh finishes **814/827 compilations,0 gains/0 losses**; own/closure joining continues. [Complete census](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T022753Z/analysis.md),[current compiler checkpoint](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T043830Z/sched-compile/analysis.md).

**553 compiled but unlinked:351 named rejects /92 unchecked /110 runtime obligations.** Cause-only ranking below uses the completed source census; later entry recipes remain separate.

| Normalized named stop | Functions | Owners |
|---|---:|---|
| Native argument pointee must be scalar/scalar-only struct | 77 | P/V |
| Unbounded minimum offset on per-CPU pointer | 65 | U/V |
| Invalid scalar memory access | 22 | U/V |
| Must be referenced or trusted | 18 | U/V |
| Write into map forbidden | 17 | U/V |
| Invalid variable BTF-pointer offset | 17 | U/V |
| Dependency not compiled | 0 named;6 unchecked | P/U/V/SC |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |

[Every exact cause/PC/owner](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-022753-linked261/verifier-stops.md),[full classes and uncompiled-callee ranking](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-022753-linked261/analysis.md):wake_q_add blocks525/553,do_idle2,housekeeping_setup2(overlapping source reach). Real compiled global callees are mandatory; missing bodies get dependency-not-compiled. [CPU-offset rule](../../docs/history/wk-runs/wk-cpu-offset-rule-20261017T041505Z/paired-readback.md):98 paired roots,35 own gains/0 losses(34 logic,1 initstub,0 trace-forwarders),31/32 regressions restored,27 whole-object passes,closure0. Its8 new offers ultimately yield **2 logic links** through RT's packet rule. Later [8 logic-pointee offers](../rt-live/pointee-logic-analysis.md) yield0 links:7 KVM rejects/1 host refusal; next stops/owners are retained. BusyBox: current root compilation **931/1,012,+2/0**; own/closure pending. Last complete **929/188/18**,closed **1.78%**; native-set calls count as satisfied. First stops:**1 newly admitted;6 advanced(3 typed-write,2 entry-trust,1 stack);4 phase regressions**. Console/semaphore/storage blockers each reach964 overlapping paths. The80% goal needs810 closed,792 more. [Complete flags/stops/blockers](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z-result/joined-readback.md),[current compilation](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-compile/analysis.md). VFS one-shot **1,518 compiled /258 own /94 closed of1,684**;dependency349/ABI219/storage98. Uncompiled ___d_drop blocks446,free_vfsmnt378,alloc_vfsmnt181. [Data](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). Whole-image last complete **17,720 compiled /3,996 own /2,017 closed of20,965**,Δ−427/+299/−1,228. Causes:dependency9,344,indirect2,092,pointee615,extent486,inline-asm22,opcode0. [Complete table](../../docs/history/wk-runs/wk-20261015T143402Z.md). Superseded022937: **2,812 compiled/3,536 completed originals**,17,429 pending; auxiliary/native declarations separate,own/closure pending. [Frozen cutoff](../../docs/history/wk-runs/wk-full022937-compile-20261017T051825Z/analysis.md),[packet ABI cause correction](../../docs/history/wk-runs/wk-full022937-compile-20261017T051825Z/native-packet-causes/analysis.md).

Collector **189.99/200GB,bounded at05:18UTC**,watcher active. Two full raw directories. Removed6,693 pushed cost-study build/runner files; [inventory](../eval/linked364-costs/retirement.csv). Compressed evidence stays;no canonical copies. Limits unchanged;[inherited2048 versus upstream256 cap](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md),[stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md). EV usefulness remains separately measured in [eight crypto boots/five questions](../eval/crypto-continuation/analysis.md).
Completed BusyBox `20261017T030348Z`: of the original145 regressions, **1 newly admitted /0 advanced phase /4 regressed**; {'unchanged first stop': 131, 'changed stop; direction unestablished': 8, 'regressed': 4, 'position changed; direction unestablished': 1, 'newly admitted': 1}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/busybox-145.md).
Active BusyBox `20261017T062801Z`: compiler `a2515f8f2`, image `aa8331b8475b`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T062801Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.
Scoped open boundary BusyBox: **19/1,012 (1.88%) with closure**; compiled 931, own-body 185; failures by owner: V 619; U 187; P/U/V/SC (callees) 13; P 5; SC 3. 80% gap 791; image `aeda2428a840`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 929→931 (2 gained/0 lost, net +2); own_body_admitted 188→185 (13 gained/16 lost, net -3); closure_complete 18→19 (1 gained/0 lost, net +1); differing inputs, no isolated attribution. First stops: 13 newly admitted; 2 later-phase (kernel-globals2); 16 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-result/first-stop-classes.csv). Scheduler subset: trace-forwarding wrappers 0 gained/0 lost; tracepoint/perf instrumentation 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 6 gained/5 lost. Path blockers (overlapping): `do_no_restart_syscall` 975 (not_checked); `__console_unlock` 965 (not compiled); `__die_body` 965 (not_checked). Uncompiled callees: `__console_unlock` 965 (P/U/V/SC (callees)); `__down_trylock_console_sem` 965 (P/U/V/SC (callees)); `__up` 965 (P/U/V/SC (callees)).
