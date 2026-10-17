# Whole-image batch

<!-- WK REAL ENTRY -->
| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| kernel/sched | **249/827** | **65** fixed | Unmeasured |
| VFS core fs/*.c | **13/1,684** | **12** fixed | Unmeasured |
| Whole image | **352/20,965** | **154** fixed /160 any phase | Unmeasured |
| BusyBox paths | **134/1,012** | **119** fixed /125 any phase | Unmeasured |

RT adds9 scheduler logic/0 wrappers;all352 restore. Current8fea KVM replay:32 jobs,704 healthy loads/entry-byte matches,1,185 passed checks;126 spinlock observer recursion misses retained. Counters establish positive entries,not native timing ornew links. Historical339-image hits stay separate. [Actual current execution/CSV](../eval/linked352/analysis.md);[linked cohort](../../docs/history/wk-runs/wk-runtime-progress-20261015/linked352-readback.md).
<!-- END WK REAL ENTRY -->

Target **kernel/sched:** **813 compiled /323 own-body admitted /81 closure-complete** of827;delta **+1/+17/0** (`4dd5ebe17`,aeda image). Own gains17 logic/0 wrappers/0 losses. First stops17 newly admitted/20 advanced(19 dependency,1 stack)/0 regressed.518 verdict reuses/293 fresh;115.71min misses the one-hour target. [All flags/deltas/closure](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/joined-readback.md). Incremental827-only refresh `f976c2d8d` is active: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T022753Z/setup.md).

**564 compiled-but-unlinked:**355 named rejects/94 unchecked/115 own-admitted runtime obligations. Actual named verifier leaders:

| Normalized cause | Named rejects | Owners |
|---|---:|---|
| Native pointee must be scalar/scalar-only struct | 77 | P/V |
| Must be referenced or trusted | 31 | U/V |
| Invalid scalar memory access | 22 | U/V |
| Map write forbidden | 20 | U/V |
| Pointer-store destination not writable | 16 | U/V |

[Every class/owner](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked249/verifier-stops.md). Pointee77 includes8 logic/69 instrumentation;trust31 is logic. Extent67 means4 named/63 unchecked;entry42 is a linking obligation. Complete [cause-first frontier](scheduler-frontier.md) retains dependency-not-compiled6,assembly0,opcode0. Uncompiled `wake_q_add` blocks536/564 overlapping roots(U/V);`do_idle`2(U),`housekeeping_setup`2(P). Eight new unlinked own admissions have actual CPU symbolic-source refusals(P/U),**0 new links**;[716 real providers](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/entry-arrival.md).

Scoped open boundary BusyBox: **928 compiled /187 own /18 closed of1,012 (1.78%)**,delta0/0/0. First stops **0 newly admitted;0 advanced(all classes);1 regressed;1 unordered cause change**;no admission loss.80% requires792 more closed. Uncompiled `__console_unlock`,`__down_trylock_console_sem`,`__up`,`console_trylock` each block964 overlapping paths. [Exact first stops/rank](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z-result/joined-stop-changes.md).

Active BusyBox `20261016T235158Z`: **929 compiled,+1 logic(sched_balance_rq)/0 wrappers,0 losses**;own/closure pending (`f3b8d8801`,aeda). [All1,012 flags](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z-compile/joined-readback.md). Its serialized successor uses durable matching8459 inputs;active pins unchanged. Partial KVM readback:400 complete triplets,341 named roots(86 own admits/255 provisional rejects);first stops0 newly admitted/3 advanced(2 entry-trust,1 typed-write)/0 provisional regressions. Latest uncompiled source blockers:console_trylock/console_unlock/do_oops_enter_exit/nbcon_get_cpu_emergency_nesting each900 compiled roots(U). [Exact cutoff/causes/PCs](../../docs/history/wk-runs/wk-busybox-235158-partial-20261017T025320Z/analysis.md).

VFS one-shot **1,518 compiled /258 own /94 closed of1,684**;57 reuses/1,233 fresh. Causes dependency349/ABI219/storage98;uncompiled `___d_drop`446,`free_vfsmnt`378,`alloc_vfsmnt`181 overlapping blocked roots. [Counts/classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md).

Whole image last complete **17,720 compiled /3,996 own /2,017 closed of20,965**;delta−427/+299/−1,228,972 own gains/673 losses. Largest normalized causes:dependency-not-compiled9,344,indirect targets2,092,pointee615,extent486;inline-asm POP64r22,unimplemented-opcode0. Uncompiled trace/missing-binding/asm leaves each block15,492 overlapping roots. [All flags/classes/callee ranking](../../docs/history/wk-runs/wk-20261015T143402Z.md). Actual compiled callee bodies are required;missing bodies receive dependency-not-compiled.

**Full022937 active**:fixed cutoff1,383 units includes178 originals(94 compiled/63 failures/21 declared native) and1,205 auxiliaries. All63 original failures lack live storage(U);own/closure pending. [Every row/cause](../../docs/history/wk-runs/wk-full022937-compile-20261017T025719Z/analysis.md). Full015712/scheduler014628 lost borrowed e77 ELF;host interruptions receive no verifier-regression credit. Old054519 raw removed after pushed analysis/CSVs;compact output archive retained. Images/frame IR moved by rename withold-path symlinks,**0 canonical copies**. Cache collector **190/200GB,bounded**;two full raw directories. [Live runs/input failures/retirement](../../docs/history/wk-runs/wk-durable-inputs-20261017/analysis.md). Limits unchanged;historical2048-subprogram cap versus upstream256 remains [disclosed](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md);[stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md).

<!-- WK HUB BOARD -->
Six declared native hubs:scoped+0 compiled/own/closure;[bounded evidence](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).
<!-- END WK HUB BOARD -->

EV/WK:all8 crypto boots pass(339-entry research cohort,0 new links);1,695,744 crypto pairs,30 active faulty-load refusals,52/60 switch requests overlap timed loops. Explicitly unlocked costs fall46–55%/30%/6.7% at64B/1KiB/16KiB;locked zero-hit and0.836–2.002 copy controls retained. No kernel per-call/general-speed claim. [Five RQs and CSVs](../eval/crypto-continuation/analysis.md). EV42 scratch and41 older pushed raw runs retired;EV39 active inputs retained.
