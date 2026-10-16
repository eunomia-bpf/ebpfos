# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (largest coherent switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **237/827**;192 logic/42 instrumentation/3 forwarders | **60/827** observed (281 cohort) | Unmeasured for scheduler entries |
| VFS core fs/*.c | **6/1,684** | **5/1,684** observed | get_next_ino:55→130/60ns median;other5 unmeasured |
| Whole image (same scoped switch) | **281/20,965**;237 scheduler/44 other functions | **92/20,965** observed | 2 fs entries:+5..75ns median;other279 unmeasured |
| BusyBox paths | **72/1,012** | **59/1,012** members observed | 2 entries only:get_next_ino55→130/60ns;has_pid_permissions100→130/130ns |

Current RT281 cohort:281 linked/92 observed;237/60 scheduler,72/59 BusyBox,6/5 VFS-core. Two filesystem entries cost+5..75ns median versus native;other279 unmeasured. Ordinary whole-command ratios:BusyBox0.922–1.005x,RR0.577–1.055x,accounting1.660–1.814x,pipe1.005–1.116x. [Exact native/copy distributions and scope](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev23-readback.md). No causal compiler-cost attribution. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Target **kernel/sched (827 originals)**: **809 compiled /307 own-body admitted /81 closure-complete**; delta−1/0/0 (2 new initstub compilations,3 logic losses:__schedule,set_rq_offline,set_rq_online now lack real kernel storage,U). Own admission gains/losses:logic0/0,forwarders0/0,instrumentation0/0,init0/0. First stops0 new/2 advances/11 regressions.806 fresh KVM receipts; all827 closure flags reproduced.76.32min; under-hour target unmet. Compilerdefed552f,image56dee84a9d81. [Readback/CSVs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T151203Z/joined-readback.md). Incremental compiler refresh `2a977186c` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T201949Z/setup.md).

Linking: **572 compiled scheduler functions remain unlinked**:333 named WK rejections/121 unchecked/118 own-admitted. Causes:pointee80(P/V),extent66(P/V),entry42(P/SC/RT;U/V),dependency37(callee owners),trust26(U/V). Storage losses have5 stale class VAR offsets(U/P/SC);replenish_dl_new_period passes RT loads but has no entry site(RT/SCH). U33 helper-link advances and SCH10 refusals add0 admissions/links. [Every cause/function/owner and queued fixes](../../docs/history/wk-runs/wk-sched-linked-gap-20261016T1331Z/current-151203/compiler-handoffs.md).

PX2 paired scheduler prototype:286 known admitted/827,150 reference;0 latest gains/losses,2 first-stop advances. Separate checked task-word fragment−0.303..+0.625ns versus bounded BPF;no native full-body/entry price. [Census/cost scope](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/record-checks-readback.md).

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
Completed BusyBox `20261016T180014Z`: of the original145 regressions, **0 newly admitted /0 advanced phase /1 regressed**; {'unchanged first stop': 129, 'changed stop; direction unestablished': 15, 'regressed': 1}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/busybox-145.md).
Scoped open boundary BusyBox: **18/1,012 (1.78%) with closure**; compiled 928, own-body 187; failures by owner: V 609; U 195; P/U/V/SC (callees) 13; P 5; SC 3. 80% gap 792; image `56dee84a9d81`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 928→928 (0 gained/0 lost, net +0); own_body_admitted 190→187 (1 gained/4 lost, net -3); closure_complete 18→18 (0 gained/0 lost, net +0); differing inputs, no isolated attribution. First stops: 1 newly admitted; 0 later-phase (); 4 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T180014Z-result/first-stop-classes.csv). Scheduler subset: trace-forwarding wrappers 0 gained/0 lost; tracepoint/perf instrumentation 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 0 gained/1 lost. Path blockers (overlapping): `do_no_restart_syscall` 974 (not_checked); `__console_unlock` 964 (not compiled); `__die_body` 964 (not_checked). Uncompiled callees: `__console_unlock` 964 (P/U/V/SC (callees)); `__down_trylock_console_sem` 964 (P/U/V/SC (callees)); `__up` 964 (P/U/V/SC (callees)).
