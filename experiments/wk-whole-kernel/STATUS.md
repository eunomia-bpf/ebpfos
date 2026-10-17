# Whole-image batch

<!-- WK REAL ENTRY -->
| Scope | Linked in place | Running at real entry¹ | Per-call cost against native |
|---|---:|---:|---|
| kernel/sched | **240/827** | 61 | Unmeasured |
| VFS core fs/*.c | **13/1,684** | 12 | Unmeasured |
| Whole image | **343/20,965** | 147 fixed /153 any phase | Unmeasured |
| BusyBox paths | **134/1,012** | 115 fixed /121 any phase | Unmeasured |

SCH `update_rq_clock` adds **1 scheduler logic function /0 wrappers**; scheduler links comprise195 logic/42 instrumentation/3 forwarders. All343 native symbols and7,168 entry-byte checks pass. `cpu_util` admits but needs scalar-tail native-entry transport(SC/RT). ¹Observed hits cover the exact retained339-function EV cohort; four later arrivals have no hit credit. [Actual switches and CSVs](../../docs/history/wk-runs/wk-runtime-progress-20261015/linked343-readback.md).
<!-- END WK REAL ENTRY -->

Target **kernel/sched (827 originals)**: **813 compiled / 323 own-body admitted / 81 closure-complete**; compiler `4dd5ebe17`, image `aeda2428a840`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/analysis.md). Delta compiled/own-body/closure: +1/+17/+0. First stops: 17 newly admitted /20 advanced phase /0 regressed. Own gains/losses: trace-forwarding wrappers 0/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 17/0.

**572 compiled-but-unlinked scheduler functions:**339 named rejects /117 unchecked /116 own-admitted runtime obligations. Ranked causes: pointee76(P), extent67(V;4 rejects/63 unchecked), entry42(SC;already own-admitted), dependency-not-compiled30(SCH/callee owners), trust29(U/V), typed-write25(U/V); inline asm0, unimplemented opcode0. [Every cause/function/owner](scheduler-frontier.md). Old-cohort uncompiled `sched_balance_rq`/`wake_q_add` each reach543 overlapping gap roots; the active checkpoint recovers the former, while `wake_q_add` reaches710/813 compiled roots. These source-reach denominators differ. RT links newly eligible functions at each switch point.

Latest scoped SCH callback rule advances10 logic graphs:9 next stop at code-pointer storage(SC/U/V),1 callback extent(SC/P/V). **0 admissions/complete graphs/new links;240 unchanged.** [20 actual named triplets and416 real provider definitions](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/callback-linkage-readback.md). Scoped advances do not rewrite the frozen primary census.

Scoped open boundary BusyBox: **928 compiled /187 own /18 closure of1,012 (1.78%)**, delta0/0/0 (`5b41ac32a`, image`56dee84a9d81`). First stops: **0 newly admitted;0 advanced (all classes);1 regressed;1 unordered cause change**. `irq_can_handle_pm`: pre-body ABI refusal(SCH/P); `handle_edge_irq`: changed write stop(U/V). No admission loss.916 exact reuses/10 fresh checks.80% requires792 more closed; uncompiled `__console_unlock`, `__down_trylock_console_sem`, `__up`, `console_trylock` each block964 overlapping paths. [Every first stop and delta](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z-result/joined-stop-changes.md).

Active BusyBox `20261016T235158Z`: **929 compiled,+1 logic(sched_balance_rq)/0 wrappers,0 losses** (`f3b8d8801`, image`aeda2428a840`); own/closure pending. [Actual gained body and all1,012 flags](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z-compile/joined-readback.md). Both scoped successor queues coalesce compiler changes with the verified8501-ID formatter guest`e77eaca3f9ca`; active pins remain fixed. [Bootstrap/queue](../../docs/history/wk-runs/wk-formatter-catalog-20261017T005847Z/handoff.md).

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

Uncompiled `__traceiter_mmap_lock_released`, missing bound tracepoint and `asm_exc_invalid_op` each block15,492 overlapping roots. Real compiled callee bodies are required; unavailable bodies mean dependency-not-compiled. **Full054519 remains blocked:**17,739 originals+427 auxiliaries compiled, own/closure unmeasured; exact deleted`ed055/b289` image/BTF required. [All compile flags](../../docs/history/wk-runs/wk-20261016T054519Z-compile-readback/analysis.md), [input-loss evidence](../../docs/history/wk-runs/wk-full-input-loss-20261016.md).

Cache **190/200GB**, collector active; only two full raw directories retained. Verified lossless output codec reduces the same saved tar33.22→8.63MB; future guest copies adopt it without changing BPF, loader or proof budgets. No completed-cycle speedup yet. [Controls/override/retirement](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/codec-activation.md). Historical **2,048 subprogram cap vs upstream256** remains disclosed; other limits unchanged. [Stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md), [limit readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).

<!-- WK HUB BOARD -->
Six declared native hubs retain scoped+0 compiled/own/closure; [separate bounded evidence](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).
<!-- END WK HUB BOARD -->

EV handoff now owned by WK:crypto client on ordinary mm code has4/8 primary boots complete;339-entry research cohort,0 new links. Counters/reversed controls pending;no per-call/general speed claim. [Five RQs/actual measurements](../eval/crypto-continuation/analysis.md). Removed41 pushed EV raw runs(5.956GB allocated);EV39 input foundation/EV42 active run retained. [Removal extract](../../docs/history/wk-runs/wk-ev-raw-retirement-20261017/analysis.md).
