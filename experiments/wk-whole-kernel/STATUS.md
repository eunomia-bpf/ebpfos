# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (largest coherent switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **237/827**;192 logic/42 instrumentation/3 forwarders | 58 originals observed (272-entry cohort) | Current unmeasured; task_woken_rt:80→150/140ns (224 cohort) |
| VFS core fs/*.c | **6/1,684** | 4 observed (272-entry cohort) | Unmeasured per function |
| Whole image (same scoped switch) | **281/20,965**;237 scheduler/44 other functions | 88 observed (272-entry cohort) | Current unmeasured; separate EV18 one-entry memory:30→40ns prev/30→30ns next |
| BusyBox paths | **72/1,012** | 56 members observed (272-entry cohort) | Unmeasured per function |

Largest coherent RT switch:281 linked/237 scheduler/72 BusyBox/6 VFS-core; current hits/costs unmeasured.0 new links in this RT step; all281 resident bindings retained. replenish_dl_new_period loads0/0 but cold linking refuses ENOENT(no ftrace site). [Actual arms/refusal/owners](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/linked281-readback.md). Earlier EV272 coverage/prices remain separately scoped. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Target **kernel/sched (827 originals)**: **809 compiled /307 own-body admitted /81 closure-complete**; delta−1/0/0 (2 new initstub compilations,3 logic losses:__schedule,set_rq_offline,set_rq_online now lack real kernel storage,U). Own admission gains/losses:logic0/0,forwarders0/0,instrumentation0/0,init0/0. First stops0 new/2 advances/11 regressions.806 fresh KVM receipts; all827 closure flags reproduced.76.32min; under-hour target unmet. Compilerdefed552f,image56dee84a9d81. [Readback/CSVs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T151203Z/joined-readback.md). Incremental compiler refresh `2a977186c` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T201949Z/setup.md).

Linking: **572 compiled scheduler functions remain unlinked**:333 named WK rejections/121 unchecked/118 own-admitted. Causes:pointee80(P/V),extent66(P/V),entry contract42(P/SC/RT;U/V),dependency37(U/P/V/SC),trust26(U/V). Prior22 CPU-helper stops:20 now dependency,1 uncompiled,1 different storage-helper collision;0 admissions,not a repair. Storage losses share two boundary symbols;5 class VAR offsets mismatch ELF by1,084,928B(U/P/SC). __schedule stops30 roots;set_rq_offline9(overlap). [Every cause/function/owner](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/analysis.md). replenish_dl_new_period passes RT loads0/0 but cold link−2(no ftrace site),RT/SCH;0 link credit. U33 link advances→missing callee BTF;SCH10 refusals;0 admission/link gains. [Queued fixes/owners](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/compiler-handoffs.md).

PX2 paired scheduler prototype: frozen explicit-check recipe **286 known admitted/827**,150 reference; preceding rule+1 logic/0 wrappers; latest NULL composition0 gains/0 losses,2 first-stop advances;337 refused/155 unchecked/49 uncompiled. Separate task-word-load fragment checked-minus-bounded-BPF medians−0.303..+0.625ns; identical-code control−0.303..+0.313ns; no native worker/full-body/live-entry price. [Latest census](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/null-checks-readback.md); [recomputed cost scope](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/record-checks-readback.md).

Active BusyBox `20261016T180014Z`: compiler `a3dabadab`, image `56dee84a9d81`; own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Root compilation: **928/1012**; 0 gains/0 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-compile/analysis.md).

VFS core **fs/*.c (1,684 originals)**: one-shot; **1,518 compiled /258 own /94 closure of1,684**; compilerc6d99311d,image4523b5a21be1.57 cached/1,233 fresh; causes dependency349/component ABI219/storage98. Uncompiled `___d_drop`446/`free_vfsmnt`378/`alloc_vfsmnt`181 roots (overlap). BusyBox subset260/24/2 of287. [Counts/classes/blockers](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). One-shot census adds0 links; current RT cohort has6 VFS-core links; no census repeat queued.

**Whole image143402:** **17,720 compiled /3,996 own /2,017 closure of20,965**; compiler2896cca7973c,image5b663475275d. Delta−427/+299/−1,228; own972 gains/673 losses. BusyBox closure23; scheduler gains/losses:logic54/20,trace-forwarders40/0,instrumentation1/0. [Counts/causes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md), [kind split](../../docs/history/wk-runs/wk-20261015T143402Z-delta-readback.md). Canonical IR/BTF match; guest changed. Sole cached full successor054519:host compile17,739/20,965 originals+427 auxiliaries;KVM/closure pending,no comparable compiler baseline. [Checkpoint](../../docs/history/wk-runs/wk-20261016T054519Z.md).

| Normalized cause | Functions |
|---|---:|
| dependency not compiled | 9344 |
| unresolved indirect call target set before BPF code generation | 2092 |
| native argument pointee must be scalar/scalar-only struct | 615 |
| reference type size cannot be determined | 486 |
| unmaterialized native function address | 485 |
| invalid memory access:scalar | 318 |
| must be referenced or trusted | 282 |
| map write forbidden | 252 |
| native source ABI differs from matching-image FUNC_PROTO | 237 |
| inline assembly: POP64r requires lowering | 22 |
| unimplemented opcode | 0 |

Uncompiled `__traceiter_mmap_lock_released`, missing bound tracepoint and `asm_exc_invalid_op` each block15,492 roots (overlap). [Callee ranking](../../docs/history/wk-runs/wk-20261015T143402Z.md). Real compiled global callee bodies required; otherwise dependency-not-compiled, never placeholders. Six historical native hub probes add0/+0/+0; [scoped evidence](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).

Cache bound: latest collector189.98GB/200GB; P9 compile/verdict reuse and collector active. Completed generated units/load objects retire after analysis/CSV push; compressed sources/verdicts remain. Two full raw runs retained; no canonical IR/BTF/image copies. [Retirement evidence](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T134827Z/payload-retirement.md).

**Verifier limit caveat:** historical2,048 subprograms versus upstream256; unchanged budgets, no claim of upstream-budget admission. [Frozen stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md). [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).
Scoped open boundary BusyBox: **928 compiled /190 own /18 closure of1,012 (1.78%)**; delta+2/+23/0;0 losses. First stops23 new/6 advanced(other4,native-ABI2)/0 regressed; every cause/PC compared. Scheduler own gains:4 logic,0 forwarder/instrumentation/init.927 fresh KVM receipts; image56dee84a9d81.80% closure gap792. Uncompiled path blockers:__console_unlock,__down_trylock_console_sem,__up each963(overlap); high-level logic stays compiled. [Results/classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T145558Z-result/analysis.md).
