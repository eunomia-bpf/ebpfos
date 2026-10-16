# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (latest tested switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **188/827** | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| VFS core fs/*.c | **5/1,684** | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| Whole image (same scoped RT switch) | **230/20,965**;188 scheduler/42 other modules | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| BusyBox paths | **60/1,012** | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |

Latest RT switch:230 active together in two waves, preserving224 residents and adding6 scheduler entries in one arrival journal. Normal/forced restoration and3,644 entry-byte checks pass; one ambiguous cpuidle_driver load stays native, zero cold/controller errors. Complete BusyBox output matches separate native Linux.57 image-link and18 producer controls pass;676 actual instructions/9 native caller edges dumped. Individual hits/differentials/per-call costs remain unmeasured; zero new timing studies. [Scoped run and code](../rt-live/descriptor-analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Whole image `143402Z`: **17,720 compiled /3,996 own-body admitted /2,017 closure-complete of20,965**; compiler `2896cca7973c`, image `5b663475275d`. Delta **−427/+299/−1,228**; own972 gains/673 losses. Full-run BusyBox closure23/1,012;80% gap787. Scheduler own gains/losses:logic54/20,trace-forwarders40/0,instrumentation1/0. [Counts/classes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md), [kind split](../../docs/history/wk-runs/wk-20261015T143402Z-delta-readback.md). Canonical IR/BTF match; guest changed. Sole cached full successor is active.

Target **kernel/sched (827 originals)**: **778 compiled / 271 own-body admitted / 80 closure-complete**; compiler `fab7fa73a`, image `4523b5a21be1`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T062409Z/analysis.md). Delta compiled/own-body/closure: +216/+62/+5. First stops: **64 newly admitted /230 advanced (169 native-frame,58 dependency,3 outside-binding) /2 regressed**. Own gains/losses: trace-forwarding wrappers 1/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 1/0; scheduler logic and initialization 62/2. Incremental compiler refresh `3637ae62a` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T074400Z/setup.md). Internal uncompiled leaders:`__schedule`,`enqueue_task_dl`,`replenish_dl_entity`,`sched_balance_rq`,`wake_q_add`:649 roots each (overlap). Regressions:`pick_task_idle` return@12;`print_dl_stats` authority@19; typed inputs retained. Compiler-only checkpoint: **778/827** (0 gains/0 losses); own-body/closure pending. [CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T074400Z/sched-compile/analysis.md).

PX2 paired scheduler checkpoint:562 compiled;118 proof/217 checked own-body (**59 logic/39 trace-forwarder/1 boot gains,0 losses**). Different recipe from WK271; adds0 link/closure credit. New word guard:+2 logic,0 losses; fixture median0.625ns is not native scheduler call cost. [All827/causes/costs](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/word-readback.md).

Completed scoped BusyBox `025403Z`: **538 compiled /100 own-body /18 closure of1,012**;80% gap792. Delta−338/−37/0. First stops:**1 newly admitted/7 advanced (6 real-storage,1 argument-authority)/441 regressed**. Original145:6 own;0 new/1 advanced/87 regressed. Scheduler own gains/losses:logic0/3,wrappers0/0. Causes:missing frame367(WK),dependency127,storage91(U). Uncompiled blockers:`preempt_schedule_common`821,`_raw_spin_unlock`714,`_raw_spin_unlock_irqrestore`682 (overlap). [Names/positions/owners](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-result/analysis.md). Cohort differs from full/runtime; admission adds no entry/cost credit. Full-run failure ranking by normalized cause alone; idioms only in linked breakdowns.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9344 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2092 | SC |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 615 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 486 | V |
| types: unmaterialized native function address | 485 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 318 | V |
| ownership: # must be referenced or trusted | 282 | U |
| memory_write_authority: write into map forbidden, value_size=# off=# size=# | 252 | V |
| native-boundary: source ABI differs from matching-image FUNC_PROTO | 237 | P |
| inline assembly: opcode=POP64r; memory instruction requires its lowering: POP64r | 22 | P |
| codegen: unimplemented opcode | 0 | U |

Uncompiled `__traceiter_mmap_lock_released` blocks15,492 functions; missing `__ebpfos_bound_tp_func_mmap_lock_released` and `asm_exc_invalid_op` likewise15,492 each (overlap,SC). Real global callee bodies required; no placeholders. [Ranking/CSV](../../docs/history/wk-runs/wk-20261015T143402Z.md). Link newly verified functions independently at each switch; bind callers directly, pending entries stay native. [271 admitted/778 compiled scheduler source inputs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T062409Z/whole-module-inputs.md). Cache:collector190.00GB/200GB; independent readback192.48GB before collection. Removed1.10GB pushed obsolete raw/preparation; active inputs retained. [Cache CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md), [removed paths](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/payload-retirement.md).

**Verifier limit caveat:** these WK images retain historical2,048 subprograms versus upstream256; counts do not establish upstream-budget admission. [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md). No limits changed.
Active BusyBox `20261016T055349Z`: compiler `523bda0f7`, image `4523b5a21be1`; own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T055349Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Serial queue: committed66e325660 follows audited publication/retirement. [Request/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T055349Z-followup.md). Root compilation: **877/1012**; 346 gains/7 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T055349Z-compile/analysis.md).

VFS core **fs/*.c (1,684 originals)**: **1,518 compiled /166 compiler failures**; own-body/closure pending. Compiler `c6d99311d`, image `4523b5a21be1`. Causes:storage98, outside binding24, inline C-call/DF22, indirect10, argument ABI5, native ABI4, typed pointer exchange3. [Counts/classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/vfs-compile/analysis.md), [internal blockers](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/vfs-compile/internal-frontier.md). One-shot verifier phase continues.
