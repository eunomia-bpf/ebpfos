# Whole-image batch

<!-- WK REAL ENTRY -->
| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| kernel/sched | **255/827** | Unmeasured on current image | Unmeasured |
| VFS core fs/*.c | **13/1,684** | Unmeasured on current image | Unmeasured |
| Whole image | **358/20,965** | Unmeasured on current image | Unmeasured |
| BusyBox paths | **134/1,012** | Unmeasured on current image | Unmeasured |

RT adds4 scheduler logic/0 wrappers on new8518 imageaa83;all358 restore under one journal,3,580 entry-byte checks pass.338 prior triples exact;16 graphs differ. Earlier8fea replay measured65 scheduler/12 VFS/154 whole/119 BusyBox fixed-window entries;hits do not transfer. [Current cohort/physical readback](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked255/analysis.md);[earlier counters](../eval/linked352/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Target **kernel/sched:** **813 compiled /323 own-body admitted /81 closure-complete** of827;delta **+1/+17/0** (`4dd5ebe17`,aeda image). Own gains17 logic/0 wrappers/0 losses. First stops17 newly admitted/20 advanced(19 dependency,1 stack)/0 regressed.518 verdict reuses/293 fresh;115.71min misses the one-hour target. [All flags/deltas/closure](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/joined-readback.md). Incremental827-only refresh `f976c2d8d` is active: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T022753Z/setup.md). Compiler-only checkpoint: **814/827** (1 gains/0 losses); own-body/closure pending. [CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T022753Z/sched-compile/analysis.md). Next serialized cut uses currentaa83/8518 bindings;[exact inputs/queue](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked255/scheduler8518-queue.md).

**558 compiled-but-unlinked:**353 named rejects/94 unchecked/111 own-admitted runtime obligations. Actual named verifier leaders:

| Normalized cause | Named rejects | Owners |
|---|---:|---|
| Native pointee must be scalar/scalar-only struct | 77 | P/V |
| Must be referenced or trusted | 31 | U/V |
| Invalid scalar memory access | 22 | U/V |
| Map write forbidden | 18 | U/V |
| Pointer-store destination not writable | 16 | U/V |
| Dependency not compiled | 0 | P/U/V/SC |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |

[Every class/PC/owner](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked255/verifier-stops.md). Pointee77 splits8 logic/69 instrumentation;trust31 is logic. Extent67 is4 named/63 unchecked;entry42 is linking. Full [cause-first frontier](scheduler-frontier.md) retains dependency6/asm0/opcode0. Uncompiled `wake_q_add` blocks530/558 overlapping roots(U/V). Six new links remove2 primary map-write rejects and4 ABI obligations;no duplicate source-admission credit. Earlier8 own-admission entry offers retain their dated9fee CPU-source refusal,0 links;[actual716 providers](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/entry-arrival.md).

Active BusyBox `20261017T030348Z`: compiler `6790ae2fb`, image `aeda2428a840`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Serial queue: currentaa83/8518;[plan/CSV](../../docs/history/wk-runs/wk-busybox-030348-8518-queue.md).

VFS one-shot **1,518 compiled /258 own /94 closed of1,684**;57 reuses/1,233 fresh. Causes dependency349/ABI219/storage98;uncompiled `___d_drop`446,`free_vfsmnt`378,`alloc_vfsmnt`181 overlapping blocked roots. [Counts/classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). Whole image last complete **17,720 compiled /3,996 own /2,017 closed of20,965**;delta−427/+299/−1,228,972 own gains/673 losses. Largest normalized causes:dependency-not-compiled9,344,indirect targets2,092,pointee615,extent486;inline-asm POP64r22,unimplemented-opcode0. Uncompiled trace/missing-binding/asm leaves each block15,492 overlapping roots. [All flags/classes/callee ranking](../../docs/history/wk-runs/wk-20261015T143402Z.md). Actual compiled callee bodies are required;missing bodies receive dependency-not-compiled. **Full022937 active**:fixed cutoff1,383 units includes178 originals(94 compiled/63 failures/21 declared native) and1,205 auxiliaries. All63 original failures lack live storage(U);own/closure pending. [Every row/cause](../../docs/history/wk-runs/wk-full022937-compile-20261017T025719Z/analysis.md). Full015712/scheduler014628 lost borrowed e77 ELF;host interruptions receive no verifier-regression credit. Old054519 raw removed after pushed analysis/CSVs;compact output archive retained. Images/frame IR moved by rename withold-path symlinks,**0 canonical copies**. Cache collector **190/200GB,bounded**;two full raw directories. [Live runs/input failures/retirement](../../docs/history/wk-runs/wk-durable-inputs-20261017/analysis.md). Limits unchanged;historical2048-subprogram cap versus upstream256 remains [disclosed](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md);[stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md).

EV/WK:all8 crypto boots pass(339-entry research cohort,0 new links);1,695,744 crypto pairs,30 active faulty-load refusals,52/60 switch requests overlap timed loops. Explicitly unlocked costs fall46–55%/30%/6.7% at64B/1KiB/16KiB;locked zero-hit and0.836–2.002 copy controls retained. No kernel per-call/general-speed claim. [Five RQs and CSVs](../eval/crypto-continuation/analysis.md). EV42 scratch and41 older pushed raw runs retired;EV39 active inputs retained.
Completed BusyBox `20261016T235158Z`: of the original145 regressions, **0 newly admitted /2 advanced phase /0 regressed**; {'unchanged first stop': 143, 'advanced phase': 2}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z-result/busybox-145.md).
Scoped open boundary BusyBox: **929 compiled /188 own /18 closed of1,012 (1.78%)**,delta **+1/+1/0**,0 admission losses (`f3b8d8801`,aeda). New own admit:vma_interval_tree_augment_rotate;new compiled:sched_balance_rq. Its352-image native-entry offer refuses argument0(P/U/V),0 new loads/links;[refusal](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z-result/entry-arrival.md). First stops **1 newly admitted;6 advanced(3 typed-write,2 entry-trust,1 stack);4 phase regressions;9 unordered causes/3 PCs**. Four caller-contract refusals mask earlier body stops(P/V).16 reuses/911 fresh graphs;all927 receipts audited.80% stillneeds792 more closed. Console/semaphore/storage source blockers each964 overlapping paths. [Every flag/stop/rank/independent closure](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z-result/joined-readback.md).
