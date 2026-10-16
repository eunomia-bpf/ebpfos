# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (largest coherent switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **239/827**;194 logic/42 instrumentation/3 forwarders | Unmeasured on current image | Unmeasured on current image |
| VFS core fs/*.c | **13/1,684** | Unmeasured on current image | Unmeasured on current image |
| Whole image (same scoped switch) | **338/20,965**;239 scheduler/99 other functions | Unmeasured on current image | Unmeasured on current image |
| BusyBox paths | **129/1,012** | Unmeasured on current image | Unmeasured on current image |

Current context image9fee8d4a292c:338 links,239 scheduler/129 BusyBox/13 VFS;+16 BusyBox/+0 scheduler. Individual hits/prices remain unmeasured. [Actual switch](../../docs/history/wk-runs/wk-runtime-progress-20261015/context8459-readback.md). Prior1f EV282 observed93 entries/61 scheduler/60 BusyBox/5 VFS,with two instrumented filesystem prices;these remain separate image-scoped measurements. [Prior EV readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/catalog-evaluation-readback.md). [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Target **kernel/sched (827 originals)**: **812 compiled / 306 own-body admitted / 81 closure-complete**; compiler `05407d167`, image `aeda2428a840`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T221501Z/analysis.md). Delta compiled/own-body/closure: +3/-1/+0. First stops: 0 newly admitted /13 advanced phase /6 regressed. Own gains/losses: trace-forwarding wrappers 0/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 0/1. Incremental compiler refresh `4dd5ebe17` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T234507Z/setup.md).

Linking: **239 scheduler linked/573 compiled-but-unlinked**:340 named rejects/117 unchecked/116 admitted runtime obligations. Classes/leads:pointee76(P),extent67(V),entry42(SC),dependency30(SCH/callee owners),trust29(U/V),typed-write25(U/V);asm0/opcode0. [Every class/name/owner](scheduler-frontier.md). Current loss dequeue_task_fair atPC49(U/V) is already RT-linked under a different graph/image;0 actual link losses. Five further phase regressions stop before body checking atPC2.810 fresh verdicts/84.66min,over the one-hour target. [Exact loss/closure/input readback](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T221501Z/joined-readback.md). RT's context rule clears all16 cold refusals:338 linked/129 BusyBox/13 VFS,+0 scheduler/0 timing samples. [Controls/switch](../../docs/history/wk-runs/wk-runtime-progress-20261015/context8459-readback.md). Later U rules advance6 distinct logic bodies,4 twice/2 three times;SCH admits8 named roots but0 complete graphs;none adds links in those scoped checks. RT links every newly eligible function at the next switch point.

Completed BusyBox `20261016T205113Z`:compiler5b41ac32a/image56dee84a9d81;928/187/18,delta0/0/0.916 exact verdicts reused/10 fresh. [All1012 flags/closure/input checks](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z-result/joined-readback.md). Serialized successor coalesces committed fixes on verified aeda2428a840,same4CPU/4GiB/limits.

PX2 paired scheduler:**290 known own/827**,151 proof;latest word rule0 gains/losses. P's4 object-formal exports and32 native forwarding-frame removals await coherent guest integration;80 fewer static native instructions,0 measured cost delta. [Separate cohorts/stops](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-201949/latest-handoffs.md). P8471 matching-BTF/string handoff reports4 format advances/0 admissions;va_list/seq_buf contracts remain. Current pins stay fixed pending coherent handoff. [Producer KVM/CSV](../p-asm-files/native-string-contracts-20261016/analysis.md).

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
Completed BusyBox `20261016T205113Z`: of the original145 regressions, **0 newly admitted /0 advanced phase /0 regressed**; {'unchanged first stop': 145}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z-result/busybox-145.md).
Active BusyBox `20261016T235158Z`: compiler `f3b8d8801`, image `aeda2428a840`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T235158Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.
Scoped open boundary BusyBox: **928 compiled/187 own/18 closure of1012(1.78%)**. First stops:0 newly admitted/0 advanced/1 regressed;1 unordered cause/0 PC-only changes. irq_can_handle_pm now stops at unit ABI mismatch before body checking(SCH/P);handle_edge_irq stays rejected at a different write cause/PC(U/V). Logic/wrapper admission gains/losses0/0;0 links.80% needs792 more closed;console/semaphore callees each block964 overlapping paths. [Every changed stop/owner and exact cache scope](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T205113Z-result/joined-stop-changes.md).
