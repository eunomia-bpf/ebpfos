# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (largest coherent switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **237/827**;192 logic/42 instrumentation/3 forwarders | 58 originals observed (272-entry cohort) | Current unmeasured; task_woken_rt:80→150/140ns (224 cohort) |
| VFS core fs/*.c | **5/1,684** | 4 observed (272-entry cohort) | Unmeasured per function |
| Whole image (same scoped switch) | **279/20,965**;237 scheduler/42 other modules | 88 observed (272-entry cohort) | Current unmeasured; separate EV18 one-entry memory:30→40ns prev/30→30ns next |
| BusyBox paths | **70/1,012** | 56 members observed (272-entry cohort) | Unmeasured per function |

Largest coherent SCH switch:279 linked/237 scheduler;1 logic arrival since SCH278,0 wrapper arrivals/0 losses;8,388 entry checks over4 arms. Current hits/costs unmeasured. I/O wrappers pass source import and reject stack wait-node typing in wait_for_common_io; earlier RT update_deadline refusal is a different image/graph. [Gap/owners](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-134827/analysis.md). EV272 full window observes88 total/58 scheduler/56 BusyBox/4 VFS; [readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev13-readback.md), [one-entry memory price](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev18-readback.md). [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Target **kernel/sched (827 originals)**: **809 compiled / 307 own-body admitted / 81 closure-complete**; compiler `defed552f`, image `56dee84a9d81`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T151203Z/analysis.md). Delta compiled/own-body/closure: -1/+0/+0. First stops: 0 newly admitted /2 advanced phase /11 regressed. Own gains/losses: trace-forwarding wrappers 0/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 0/0. Incremental compiler refresh `2a977186c` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T201949Z/setup.md).

Linking: **573 compiled scheduler functions remain unlinked** (237 linked/810 compiled);341 named WK rejections/114 unchecked/118 own-admitted. Top causes: scalar-pointee80(P/V), reference extent67(P/V), entry contracts42(P/SC/RT contexts;U/V ranges), duplicate CPU helper22(U/SCH), writability/typed-storage(U/V). [All causes/functions/owners](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-134827/analysis.md). __schedule compiles but cannot link its real closure because __ebpfos_cpu_native____perf_sw_event is multiply defined. I/O wrappers pass source imports and reject stack wait-node typing at36/37.

PX2 paired scheduler prototype: frozen explicit-check recipe **286 known admitted/827**,150 reference; preceding rule+1 logic/0 wrappers; latest NULL composition0 gains/0 losses,2 first-stop advances;337 refused/155 unchecked/49 uncompiled. Separate task-word-load fragment checked-minus-bounded-BPF medians−0.303..+0.625ns; identical-code control−0.303..+0.313ns; no native worker/full-body/live-entry price. [Latest census](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/null-checks-readback.md); [recomputed cost scope](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/record-checks-readback.md).



Active BusyBox `20261016T180014Z`: compiler `a3dabadab`, image `56dee84a9d81`; own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Root compilation: **928/1012**; 0 gains/0 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-compile/analysis.md).

VFS core **fs/*.c (1,684 originals)**: one-shot; **1,518 compiled /258 own /94 closure of1,684**; compilerc6d99311d,image4523b5a21be1.57 cached/1,233 fresh; causes dependency349/component ABI219/storage98. Uncompiled `___d_drop`446/`free_vfsmnt`378/`alloc_vfsmnt`181 roots (overlap). BusyBox subset260/24/2 of287. [Counts/classes/blockers](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). Adds0 linked entries; no repeat queued.

**Whole image143402:** **17,720 compiled /3,996 own /2,017 closure of20,965**; compiler2896cca7973c,image5b663475275d. Delta−427/+299/−1,228; own972 gains/673 losses. BusyBox closure23; scheduler gains/losses:logic54/20,trace-forwarders40/0,instrumentation1/0. [Counts/causes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md), [kind split](../../docs/history/wk-runs/wk-20261015T143402Z-delta-readback.md). Canonical IR/BTF match; guest changed. Sole cached full successor054519 remains active.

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

Cache bound: latest completed collector inventory190.00GB/200GB; ongoing collection active. P9 compile/verdict caches remain active. Removed7 completed134827 scheduler generated paths/wrappers and5 completed113039 BusyBox paths after analysis/CSV push; [scheduler retirement](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T134827Z/payload-retirement.md), [BusyBox retirement](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T113039Z-result/payload-retirement.md). Two full raw runs and two owned image payloads remain; active inputs and runtime source archives are retained.

**Verifier limit caveat:** historical2,048 subprograms versus upstream256; unchanged budgets, no claim of upstream-budget admission. [Frozen stock/L1 pair](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md). [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md).
Completed BusyBox `20261016T145558Z`: of the original145 regressions, **11 newly admitted /0 advanced phase /0 regressed**; {'unchanged first stop': 128, 'newly admitted': 11, 'changed stop; direction unestablished': 5, 'position changed; direction unestablished': 1}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T145558Z-result/busybox-145.md).
Scoped open boundary BusyBox: **18/1,012 (1.78%) with closure**; compiled 928, own-body 190; failures by owner: V 559; U 242; P/U/V/SC (callees) 13; P 5; SC 3. 80% gap 792; image `56dee84a9d81`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T145558Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 926→928 (2 gained/0 lost, net +2); own_body_admitted 167→190 (23 gained/0 lost, net +23); closure_complete 18→18 (0 gained/0 lost, net +0); differing inputs, no isolated attribution. First stops: 23 newly admitted; 6 later-phase (other4/native-ABI2); 0 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T145558Z-result/first-stop-classes.csv). Scheduler subset: trace-forwarding wrappers 0 gained/0 lost; tracepoint/perf instrumentation 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 4 gained/0 lost. Path blockers (overlapping): `do_no_restart_syscall` 973 (not_checked); `__console_unlock` 963 (not compiled); `__die_body` 963 (not_checked). Uncompiled callees: `__console_unlock` 963 (P/U/V/SC (callees)); `__down_trylock_console_sem` 963 (P/U/V/SC (callees)); `__up` 963 (P/U/V/SC (callees)).
