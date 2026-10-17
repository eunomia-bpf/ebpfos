# Whole-image batch

<!-- WK REAL ENTRY -->
| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| kernel/sched | **249/827** | Unmeasured on new image | Unmeasured |
| VFS core fs/*.c | **13/1,684** | Unmeasured on new image | Unmeasured |
| Whole image | **352/20,965** | Unmeasured on new image | Unmeasured |
| BusyBox paths | **134/1,012** | Unmeasured on new image | Unmeasured |

RT reserved entries add9 logic/0 wrappers;all352 restore. Scheduler split204 logic/42 instrumentation/3 forwarders. All352 native symbols/5,206 entry-byte checks match;retained343 objects/authorities stay exact,sites change. Current image8fea differs from EV339's9fee(147 fixed/153 any-phase total hits);those older hits stay separate. P links2 scheduler bodies in a separate pair,not added to352. [Actual scopes/CSV](../../docs/history/wk-runs/wk-runtime-progress-20261015/linked352-readback.md).
<!-- END WK REAL ENTRY -->

Target **kernel/sched:** **813 compiled /323 own-body admitted /81 closure-complete** of827,delta **+1/+17/0** (`4dd5ebe17`,image`aeda2428a840`). All17 own gains are logic;0 wrappers/0 losses. First stops:17 newly admitted,20 advanced(19 dependency/1 stack),0 regressed;14 cause changes/3 PC changes unordered.811 graphs:518 exact verdict reuses/293 fresh checks;115.71min exceeds one-hour target. [Every flag/gain/input/independent closure](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/joined-readback.md). Incremental compiler refresh `f976c2d8d` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T022753Z/setup.md).

**564 compiled-but-unlinked scheduler functions:**355 named rejects/94 unchecked/115 own-admitted runtime obligations. Cause leaders:pointee77(P/V),extent67(P/V),entry42(P/RT),trust32(U/V),typed-write26(U/V),dependency-not-compiled6(callee owners);asm0/opcode0 remain [explicit](scheduler-frontier.md). Nine own gains were already RT-linked;8 new unlinked own admissions now haveactual CPU symbolic-source link refusals(P/U),0 new KVM loads/links. [716 real providers/current-tool check](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/entry-arrival.md). sched_balance_rq now compiles;[current564-root uncompiled-callee ranking](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked249/analysis.md).

Latest scoped SCH callback rule advances10 logic graphs:9 next stop at code-pointer storage(SC/U/V),1 callback extent(SC/P/V). **0 admissions/complete graphs/new links;240 unchanged.** [20 actual named triplets and416 real provider definitions](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/callback-linkage-readback.md). Scoped advances do not rewrite the frozen primary census.

Scoped open boundary BusyBox: **928 compiled /187 own /18 closure of1,012 (1.78%)**, delta0/0/0 (`5b41ac32a`, image`56dee84a9d81`). First stops: **0 newly admitted;0 advanced (all classes);1 regressed;1 unordered cause change**. `irq_can_handle_pm`: pre-body ABI refusal(SCH/P); `handle_edge_irq`: changed write stop(U/V). No admission loss.916 exact reuses/10 fresh checks.80% requires792 more closed; uncompiled `__console_unlock`, `__down_trylock_console_sem`, `__up`, `console_trylock` each block964 overlapping paths. [Every first stop and delta](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z-result/joined-stop-changes.md).

Active BusyBox `20261016T235158Z`: **929 compiled,+1 logic(sched_balance_rq)/0 wrappers,0 losses** (`f3b8d8801`, image`aeda2428a840`); own/closure pending. [Actual gained body and all1,012 flags](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z-compile/joined-readback.md). BusyBox successor coalesces current compiler changes on durable8459-ID image`aeda2428a840`;active pins remain fixed. [Input-loss recovery/queues](../../docs/history/wk-runs/wk-durable-inputs-20261017/analysis.md).

VFS core **fs/*.c:** one-shot **1,518 compiled /258 own /94 closure of1,684** (`c6d99311d`, image`4523b5a21be1`);57 reused/1,233 fresh. Causes:dependency349/ABI219/storage98. Uncompiled `___d_drop`446, `free_vfsmnt`378, `alloc_vfsmnt`181 overlapping blocked roots. [Counts/classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md).

**Completed whole image143402:** **17,720 compiled /3,996 own /2,017 closure of20,965**, delta−427/+299/−1,228;972 own gains/673 losses. Logic54/20; forwarders40/0; instrumentation1/0. [Identities, per-function delta and blocker ranking](../../docs/history/wk-runs/wk-20261015T143402Z.md).

| Normalized whole-image cause | Functions |
|---|---:|
| dependency not compiled | 9,344 |
| unresolved indirect call target set | 2,092 |
| native pointee must be scalar/scalar-only struct | 615 |
| reference extent cannot be determined | 486 |
| unmaterialized native function address | 485 |
| invalid scalar memory access | 318 |
| must be referenced or trusted | 282 |
| map write forbidden | 252 |
| native source ABI differs from image FUNC_PROTO | 237 |
| inline assembly: POP64r requires lowering | 22 |
| unimplemented opcode | 0 |

Uncompiled `__traceiter_mmap_lock_released`, missing bound tracepoint and `asm_exc_invalid_op` each block15,492 overlapping roots. Real compiled callee bodies are required; unavailable bodies mean dependency-not-compiled. **Full022937 active** on durable8459-ID image`aeda2428a840`:all20,965 originals,host compiler setup;own/closure pending. Full015712 andscheduler014628 stop on retired e77 ELF;no verifier regression. Old054519 raw retired after pushed evidence,compact output archive retained. [Exact failures/restart/zero-copy inputs](../../docs/history/wk-runs/wk-durable-inputs-20261017/analysis.md). [All compile flags](../../docs/history/wk-runs/wk-20261016T054519Z-compile-readback/analysis.md), [input-loss evidence](../../docs/history/wk-runs/wk-full-input-loss-20261016.md).

Cache **190/200GB**, collector active; only two full raw directories retained. Verified lossless output codec reduces the same saved tar33.22→8.63MB; future guest copies adopt it without changing BPF, loader or proof budgets. No completed-cycle speedup yet. [Controls/override/retirement](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/codec-activation.md). Historical **2,048 subprogram cap vs upstream256** remains disclosed; other limits unchanged. [Stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md), [limit readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).

<!-- WK HUB BOARD -->
Six declared native hubs retain scoped+0 compiled/own/closure; [separate bounded evidence](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).
<!-- END WK HUB BOARD -->

EV/WK:all8 crypto boots pass(339-entry research cohort,0 new links). Unlocked crypto-pair costs fall46–55%/30%/6.7% at64B/1KiB/16KiB;locked zero-hit and0.836–2.002 copy controls retained.30 active faulty loads refuse;52/60 switches overlap timed loops. No kernel per-call/general speed claim. [Five RQs/actual CSVs](../eval/crypto-continuation/analysis.md). Removed41 pushed EV raw runs(5.956GB allocated);EV39 active input foundation retained. [Removal extract](../../docs/history/wk-runs/wk-ev-raw-retirement-20261017/analysis.md).
