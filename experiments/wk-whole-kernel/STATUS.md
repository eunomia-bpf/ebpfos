# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (latest tested switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **188/827** | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| VFS core fs/*.c | **5/1,684** | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| Whole image (same scoped RT switch) | **230/20,965**;188 scheduler/42 other modules | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| BusyBox paths | **60/1,012** | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |

Latest RT switch:230 together in one journal, with all3 strong-atomic branch sites optimized automatically over the retained set. Mutex roots22→17 instructions each, deactivate_super54→51;13 instructions/38B removed. Normal/forced rollback restores230;2,300 entry checks, zero load/cold/controller failures, complete BusyBox output equal to separate native.10 controls/21,730 host pairs match; actual full-product ELF reproduces candidates. The collector retains tested second artifacts and dumps both generations. Individual hits/differentials/costs remain unmeasured; zero timing studies. [Scoped runtime/code evidence](../rt-live/atomic-branch-analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Whole image `143402Z`: **17,720 compiled /3,996 own-body admitted /2,017 closure-complete of20,965**; compiler `2896cca7973c`, image `5b663475275d`. Delta **−427/+299/−1,228**; own972 gains/673 losses. Full-run BusyBox closure23/1,012;80% gap787. Scheduler own gains/losses:logic54/20,trace-forwarders40/0,instrumentation1/0. [Counts/classes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md), [kind split](../../docs/history/wk-runs/wk-20261015T143402Z-delta-readback.md). Canonical IR/BTF match; guest changed. Sole cached full successor is active.

Target **kernel/sched (827 originals)**: **778 compiled / 271 own-body admitted / 80 closure-complete**; compiler `3637ae62a`, image `4523b5a21be1`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T074400Z/analysis.md). Delta compiled/own-body/closure: +0/+0/+0. First stops: **0 newly admitted/0 advanced/0 regressed;827 unchanged**. Cache:760/761 verdicts reused,1 fresh KVM program. Own gains/losses: trace-forwarding wrappers 0/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 0/0. Incremental compiler refresh `39f462e2b` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T084732Z/setup.md).

PX2 paired scheduler checkpoint: **778 compiled /282 checked own-body**, versus exact WK271: **11 logic gains/0 wrappers/0 losses**. Alternative recipe; adds0 link/closure credit. Atomic fixture0–0.15625ns copy medians are not native scheduler costs. Raw retired; source-table validation only. [All827/classes/limits](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/refresh-readback.md).

Completed scoped BusyBox `055349Z`: **877 compiled /169 own-body /20 closure of1,012**;80% gap790. Delta **+339/+69/+2** (own70 gains/1 loss; closure3/1). First stops: **70 new/417 advanced (305 native-frame,85 dependency,20 argument ABI,7 authority)/8 regressed**. Original145:13 new/81 advanced/0 regressed. Scheduler logic19 gained/0 lost; wrappers0/0. Uncompiled blockers:`__ebpfos_asm_role___get_user_nocheck_8_u_`,`__filename_parentat`,`__mmdrop`:925 roots each (overlap). [Names/classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T055349Z-result/analysis.md). Different compiler/image context; no isolated attribution or execution credit.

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

Uncompiled `__traceiter_mmap_lock_released` blocks15,492 functions; missing `__ebpfos_bound_tp_func_mmap_lock_released` and `asm_exc_invalid_op` likewise15,492 each (overlap,SC). Real global callee bodies required; no placeholders. [Ranking/CSV](../../docs/history/wk-runs/wk-20261015T143402Z.md). Link newly verified functions independently at each switch; bind callers directly, pending entries stay native. [271 admitted/778 compiled scheduler source inputs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T074400Z/whole-module-inputs.md). Cache:collector190.00GB/200GB; independent readback192.48GB before collection. Removed1.10GB pushed obsolete raw/preparation; active inputs retained. [Cache CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md), [removed paths](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/payload-retirement.md).

**Verifier limit caveat:** these WK images retain historical2,048 subprograms versus upstream256; counts do not establish upstream-budget admission. [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md). No limits changed.
Active BusyBox `20261016T084744Z`: compiler `66e325660`, image `4523b5a21be1`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.

VFS core **fs/*.c (1,684 originals)**: **1,518 compiled /166 compiler failures**; own-body/closure pending. Compiler `c6d99311d`, image `4523b5a21be1`. Causes:storage98, outside binding24, inline C-call/DF22, indirect10, argument ABI5, native ABI4, typed pointer exchange3. [Counts/classes](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/vfs-compile/analysis.md), [internal blockers](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/vfs-compile/internal-frontier.md). One-shot verifier phase continues.
