# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (largest coherent switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **239/827**;194 logic/42 instrumentation/3 forwarders | Unmeasured on current image | Unmeasured on current image |
| VFS core fs/*.c | **8/1,684** | Unmeasured on current image | Unmeasured on current image |
| Whole image (same scoped switch) | **322/20,965**;239 scheduler/83 other functions | Unmeasured on current image | Unmeasured on current image |
| BusyBox paths | **113/1,012** | Unmeasured on current image | Unmeasured on current image |

Current coherent8459 switch:322 links,239 scheduler/113 BusyBox/8 VFS;+40 BusyBox links include1 scheduler logic/0 wrappers. Individual entry hits and per-call prices remain unmeasured. [Actual switches/load outcomes](../../docs/history/wk-runs/wk-runtime-progress-20261015/busybox8459-readback.md). Earlier observations/prices keep their separate cohorts. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Target **kernel/sched (827 originals)**: **809 compiled /307 own-body admitted /81 closure-complete**,delta0/0/0;logic/forwarder/instrumentation/init gains/losses0/0.770 verdicts reused/37 changed-new KVM attempts;826 first stops unchanged/1 unordered cause change.57.78min,compiler7cde4f854/image56dee84a9d81. [Complete readback/CSVs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T211428Z/joined-readback.md). [Active221501](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T221501Z/setup.md):compiler05407d167,verified final-storage imageaeda2428a840,same4CPU/4GiB and limits;**812/827 compiled,+3 logic/0 wrappers,0 losses**(__schedule,set_rq_online/offline);own/closure pending. [Every flag/real-body check](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T221501Z/sched-compile/joined-readback.md).

Linking: **239 scheduler linked /570 compiled-but-unlinked**:333 named rejects/121 unchecked/116 WK-admitted runtime obligations. Primary classes/leads:pointee80(P),extent66(V),entry42(SC),dependency38(SCH/callee owners),typed-write26(U/V),trust26(U);asm0/opcode0. [Cause table/owners](scheduler-frontier.md). RT adds40 canonical BusyBox links together:total322/scheduler239/BusyBox113/VFS8,+1 scheduler logic/0 wrappers. Remaining123-name intake stops:26 unresolved executable-dependency sets(SCH/U/SC/P;14 actual missing-body roots),17 entry ABI(P/SCH/RT),16 cold context(RT),6 native argument contracts(P/RT/V). [All272 loads/123 outcomes/callee rank](../../docs/history/wk-runs/wk-runtime-progress-20261015/busybox8459-readback.md). SCH's frame/type rules emit22/22 real caller graphs:8 own-admitted/14 rejected,0 complete graphs/links;54 loader attempts include31 log retries. [Every next stop/owner](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/physical-types-final-readback.md). U advances6 distinct logic bodies,4 twice and2 a third time;0 new own admissions/links. Latest path rule moves2 stores53→69;46 accepted paired verdicts/6 wrong-table exclusions. [Exact logs/ELF/table hashes](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/pointer-paths-readback.md). RT links newly eligible functions at each switch point.

Active BusyBox `20261016T205113Z`:compiler5b41ac32a,image56dee84a9d81;928/1,012 host-compiled,0 gains/losses;real callee compilation/verification pending. [Checkpoint/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z-compile/analysis.md). [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z.md). Queued after205113:verified guest aeda2428a840;active pin unchanged.
Scoped open boundary BusyBox: **928 compiled /187 own /18 closure of1,012 (1.78%)**,delta0/−3/0. First stops:1 newly admitted/0 advanced/4 regressed;55 unordered classes/5 PCs. Scheduler logic0 gained/1 lost;wrappers0/0.704 verdicts reused/223 changed inputs rechecked.80% needs792 more closed functions;console/semaphore callees each block963 overlapping paths. [Every loss/cause/PC](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/admission-losses.md). Sole gain i8042_command refused runtime trust atPC17(U/V/P),0 links. [Offer](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/runtime-arrival-readback.md).

PX2 paired scheduler:**290 known own/827**,151 proof;latest word rule0 gains/losses. P's4 object-formal exports and32 native forwarding-frame removals await coherent guest integration;80 fewer static native instructions,0 measured cost delta. [Separate cohorts/stops](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/latest-handoffs.md). P's8 string interfaces await coherent registration/caller measurements;[handoff](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-211428/string-contract-handoff.md).

VFS core **fs/*.c (1,684 originals)**: **1,518 compiled /258 own /94 closure**;one-shot c6d99311d/image4523b5a21be1,57 reused/1,233 fresh. Causes:dependency349/ABI219/storage98. Uncompiled ___d_drop446/free_vfsmnt378/alloc_vfsmnt181 roots(overlap). [Counts/classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md).

**Whole image143402:** **17,720 compiled /3,996 own /2,017 closure of20,965**,delta−427/+299/−1,228;own972 gains/673 losses. Scheduler logic54/20,forwarders40/0,instrumentation1/0. Compiler2896cca7973c/image5b663475275d;changed guest. [Counts/classes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md). Full054519 interrupted:17,739 originals+427 auxiliaries compiled;3,205 original compile failures/21 declared native originals. Actual dependency stops201 originals+5 dispatch auxiliaries;source-only __console_unlock blocks14,942 overlapping roots. [All20,965 flags/classes/callee ranks](../../docs/history/wk-runs/wk-20261016T054519Z-compile-readback/analysis.md). Exact P image/BTF restoration pending;own/closure unmeasured. [Recovery](../../docs/history/wk-runs/wk-full-input-loss-20261016.md).

| Normalized cause | Functions |
|---|---:|
| dependency not compiled | 9344 |
| unresolved indirect call target set | 2092 |
| native argument pointee must be scalar/scalar-only struct | 615 |
| reference type size cannot be determined | 486 |
| unmaterialized native function address | 485 |
| invalid memory access:scalar | 318 |
| must be referenced or trusted | 282 |
| map write forbidden | 252 |
| native source ABI differs from matching-image FUNC_PROTO | 237 |
| inline assembly: POP64r requires lowering | 22 |
| unimplemented opcode | 0 |

Uncompiled __traceiter_mmap_lock_released,missing bound tracepoint,asm_exc_invalid_op each block15,492 roots(overlap). [Ranking](../../docs/history/wk-runs/wk-20261015T143402Z.md). Loads require real compiled global callees;missing bodies mean dependency-not-compiled.

Cache bound:190.00GB/200GB;latest collector releases2.59GB/3944 blobs;P9 reuse/collector active. [Actual receipt](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/cache-collector-current.md). Two full raw runs retained;17.60GB disposable interrupted-run scratch retired after pushed analysis/CSV,with compiler rows/compressed loads intact. [Receipt](../../docs/history/wk-runs/wk-full-input-loss-scratch-20261016.md). [Retirement](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T211428Z/payload-retirement.md),[remaining preparation cost](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T201949Z/preparation-cache-readback.md).

**Verifier limit caveat:** historical2,048 subprograms versus upstream256;budgets unchanged. [Stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md),[limit readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).
