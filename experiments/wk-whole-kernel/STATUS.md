# Whole-image batch

Open-boundary whole image: all20,965 originals **pending**; [live analysis/RT list](open-image/wk-open-image-20261017T054227Z/analysis.md). Latest committed compiler;checked native callees;P9 caches;4CPU/4GiB,limits unchanged.

<!-- WK REAL ENTRY -->
| Scope | Linked in place | Running at real entry, fixed/any phase | Per-call cost against native |
|---|---:|---:|---|
| Target kernel/sched | **261/827** | **66/66** | 14 sampled functions: span Δ−440..425ns; binding cost unmeasured |
| VFS core fs/*.c | **13/1,684** | **12/12** | Unmeasured |
| Whole image, same switch | **364/20,965** | **154/160** | Scheduler subset only |
| BusyBox paths | **134/1,012** | **118/124** | 7 scheduler-member span comparisons; others unmeasured |

[Coverage](../eval/linked364/analysis.md):32 jobs,728 healthy loads,55 observer recursion misses;0/6 new names observed. [Costs](../eval/linked364-costs/analysis.md):8 separate boots,256 jobs,2,912 healthy loads,114,529 spans,0 observer misses. Ordinary BusyBox medians **1.011–1.044× native**,CPU-accounting **1.539–1.977×**. Instrumented spans include body/callees/observer effects and unpaired inputs; they do not isolate binding cost. [Actual364-entry switches](../rt-live/cpu-offers-analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six native hub bodies retain scoped compiled/own/closure Δ0/0/0; [historical scope](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).
<!-- END WK HUB BOARD -->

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

[Every exact cause/PC/owner](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-022753-linked261/verifier-stops.md),[full classes and uncompiled-callee ranking](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-022753-linked261/analysis.md):wake_q_add blocks525/553,do_idle2,housekeeping_setup2(overlapping source reach). Real compiled global callees are mandatory; missing bodies get dependency-not-compiled. [CPU-offset rule](../../docs/history/wk-runs/wk-cpu-offset-rule-20261017T041505Z/paired-readback.md):98 paired roots,35 own gains/0 losses(34 logic,1 initstub,0 trace-forwarders),31/32 regressions restored,27 whole-object passes,closure0. Its8 new offers ultimately yield **2 logic links** through RT's packet rule. Later [8 logic-pointee offers](../rt-live/pointee-logic-analysis.md) yield0 links:7 KVM rejects/1 host refusal; next stops/owners are retained.

BusyBox: current root compilation **931/1,012,+2/0**; own/closure pending. Last complete **929/188/18**,closed **1.78%**; native-set calls count as satisfied. First stops:**1 newly admitted;6 advanced(3 typed-write,2 entry-trust,1 stack);4 phase regressions**. Console/semaphore/storage blockers each reach964 overlapping paths. The80% goal needs810 closed,792 more. [Complete flags/stops/blockers](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z-result/joined-readback.md),[current compilation](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z-compile/analysis.md).

VFS one-shot **1,518 compiled /258 own /94 closed of1,684**;dependency349/ABI219/storage98. Uncompiled ___d_drop blocks446,free_vfsmnt378,alloc_vfsmnt181. [Data](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md).

Whole-image last complete **17,720 compiled /3,996 own /2,017 closed of20,965**,Δ−427/+299/−1,228. Causes:dependency9,344,indirect2,092,pointee615,extent486,inline-asm22,opcode0. [Complete table](../../docs/history/wk-runs/wk-20261015T143402Z.md). Superseded022937: **2,812 compiled/3,536 completed originals**,17,429 pending; auxiliary/native declarations separate,own/closure pending. [Frozen cutoff](../../docs/history/wk-runs/wk-full022937-compile-20261017T051825Z/analysis.md),[packet ABI cause correction](../../docs/history/wk-runs/wk-full022937-compile-20261017T051825Z/native-packet-causes/analysis.md).

Collector **189.99/200GB,bounded at05:18UTC**,watcher active. Two full raw directories. Removed6,693 pushed cost-study build/runner files; [inventory](../eval/linked364-costs/retirement.csv). Compressed evidence stays;no canonical copies. Limits unchanged;[inherited2048 versus upstream256 cap](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md),[stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md). EV usefulness remains separately measured in [eight crypto boots/five questions](../eval/crypto-continuation/analysis.md).
