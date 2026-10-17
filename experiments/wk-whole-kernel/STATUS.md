# Whole-image batch

<!-- WK REAL ENTRY -->
| Scope | Linked in place | Running at real entry | Per-call cost against native |
|---|---:|---|---|
| kernel/sched | **255/827** | **66** fixed-window functions | Unmeasured |
| VFS core fs/*.c | **13/1,684** | **12** fixed-window functions | Unmeasured |
| Whole image | **358/20,965** | **154** fixed /160 any phase | Unmeasured |
| BusyBox paths | **134/1,012** | **118** fixed /124 any phase | Unmeasured |

Current aa83/8518 image: 716 healthy loads, 716 matching entry-byte checks, 1,203 passing checks and32 completed jobs. All6 newly selected functions havezero observed entries; 70 spinlock observer recursion misses make counts lower bounds. No native timing arm. [Actual execution/20 CSVs](../eval/linked358/analysis.md). RT adds4 scheduler logic/0 trace-forwarding wrappers; all358 restore under one journal. [Linked cohort and physical readback](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked255/analysis.md).
<!-- END WK REAL ENTRY -->

Target **kernel/sched:** last complete **813 compiled /323 own-body admitted /81 closure-complete** of827, delta **+1/+17/0** (4dd5/aeda); own gains17 logic/0 wrappers/0 losses. First stops:17 newly admitted,20 advanced(19 dependency/1 stack),0 regressed. 518 verdict reuses/293 fresh graphs;115.71min misses the one-hour target. [Every flag/delta/independent closure](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/joined-readback.md). Active f976/aeda refresh has **814 compiled** (+1/0 losses); admission/closure pending. [Compiler checkpoint](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261017T022753Z/sched-compile/analysis.md). Next serialized cut uses aa83/8518 bindings,coalesced changes and8/6 host workers(same4CPU/4GiB guest); [exact inputs/queue](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked255/scheduler8518-queue.md).

**558 compiled but unlinked:**353 named verifier rejects /94 unchecked bodies /111 own-admitted runtime obligations. Named leaders:

| Normalized cause | Named rejects | Owners |
|---|---:|---|
| Native pointee must be scalar/scalar-only struct | 77 | P/V |
| Must be referenced or trusted | 31 | U/V |
| BTF pointer has a variable offset | 23 | U/V |
| Invalid scalar memory access | 22 | U/V |
| Map write forbidden | 18 | U/V |
| Pointer-store destination not writable | 16 | U/V |
| Dependency not compiled | 0 | P/U/V/SC |
| Inline assembly | 0 | P |
| Unimplemented opcode | 0 | U |

[Every stop/PC/subprogram/owner](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-234507-linked255-cause-only/verifier-stops.md). Pointee77 splits8 logic/69 instrumentation; trust31 is logic. Variable-offset23 merges9 record-name keys;verdicts/PCs unchanged. Extent67 means4 named/63 unchecked; entry42 is linking. The [complete cause-first frontier](scheduler-frontier.md) retains dependency6, assembly0, opcode0. Uncompiled `wake_q_add` blocks530/558 overlapping source closures(U/V). Six new links remove2 old map-write stops and4 ABI obligations; no duplicate source-admission credit.

Active BusyBox `20261017T030348Z`: compiler6790/aeda; compilation/admission/closure pending. [Setup](../../docs/history/wk-runs/wk-busybox-open-scope-20261017T030348Z.md). Serial queue: aa83/8518 with committed compiler changes; [plan/CSV](../../docs/history/wk-runs/wk-busybox-030348-8518-queue.md). Last complete **929 compiled /188 own /18 closed of1,012 (1.78%)**, delta **+1/+1/0**,0 admission losses. First stops: **1 newly admitted;6 advanced(3 typed-write/2 entry-trust/1 stack);4 phase regressions**;9 cause/3 PC changes unordered. Four caller-contract refusals mask older body stops. 16 reuses/911 fresh graphs; all927 receipts audited. Console/semaphore/storage blockers each reach964 overlapping paths;80% needs792 more closed. The new VMA own admission refuses native-entry argument0 on its then-current352 image(P/U/V),0 new links. [Flags/stops/blockers/closure](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z-result/joined-readback.md).

VFS one-shot: **1,518 compiled /258 own /94 closed of1,684**; dependency349/ABI219/storage98. Uncompiled `___d_drop` blocks446,`free_vfsmnt`378,`alloc_vfsmnt`181 overlapping roots. [Counts/classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). Whole-image last complete: **17,720 compiled /3,996 own /2,017 closed of20,965**, delta−427/+299/−1,228. Causes: dependency9,344,indirect targets2,092,pointee615,extent486,inline-asm POP64r22,opcode0. [Every flag/class/callee rank](../../docs/history/wk-runs/wk-20261015T143402Z.md). Full022937 continues through2,300/22,788 prepared units; these include auxiliaries, not extra originals. [Frozen partial original-function extract](../../docs/history/wk-runs/wk-full022937-compile-20261017T025719Z/analysis.md).

Real compiled global callees are mandatory; missing bodies receive dependency-not-compiled. Cache collector **189.95/200GB, bounded**; two full raw directories. Pushed metadata build removed; no canonical copies. [Durable inputs/retirement](../../docs/history/wk-runs/wk-durable-inputs-20261017/analysis.md). Configuration/limits unchanged; historical2048-subprogram cap versus upstream256 remains [disclosed](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md); [stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md).

EV/WK:8 crypto boots,1,695,744 pairs,30 active faulty-load refusals,52/60 switches overlap timed loops. Conditional unlocked costs fall46–55%/30%/6.7% at64B/1KiB/16KiB; locked zero-hit/copy controls remain. No kernel per-call/general-speed claim. [Five research questions/CSVs](../eval/crypto-continuation/analysis.md).

<!-- WK HUB BOARD -->
Six scoped native hub bodies retain compiled/own/closure delta+0/+0/+0. [Evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).
<!-- END WK HUB BOARD -->
