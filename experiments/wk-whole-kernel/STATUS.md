# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (latest tested switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **140/827** | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| VFS core fs/*.c | **5/1,684** | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| Whole image (same RT switch) | **181/20,965**;140 scheduler/41 other modules | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| BusyBox paths | **49/1,012** | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |

Latest RT switch:181 entries active together; scheduler140, other modules41, canonical BusyBox49, VFS core5. Individual hits and per-call costs remain unmeasured; one direct entry JMP, no per-call manager/lookup. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | no | native | original native kfunc: _copy_from_user; callers are separate verification units | P |
| `copy_from_kernel_nofault` | no | native | original native kfunc: copy_from_kernel_nofault; callers are separate verification units | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | native | original native kfunc: __SCT__apic_call_read; callers are separate verification units | SC |
| `__ebpfos_bound_apic_call_write` | no | native | original native kfunc: __SCT__apic_call_write; callers are separate verification units | SC |
| `__mod_zone_page_state` | no | native | original native kfunc: __mod_zone_page_state; callers are separate verification units | U |
| `_prb_read_valid` | no | native | original native kfunc: _prb_read_valid; callers are separate verification units | U |
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Whole image `143402Z`: **17,720 compiled /3,996 own-body admitted /2,017 closure-complete of20,965**; compiler `2896cca7973c`, image `5b663475275d`. Delta **−427/+299/−1,228**; own972 gains/673 losses. Full-run BusyBox closure23/1,012;80% gap787. Scheduler own gains/losses:logic54/20,trace-forwarders40/0,instrumentation1/0. [Counts/classes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md), [kind split](../../docs/history/wk-runs/wk-20261015T143402Z-delta-readback.md). Canonical IR/BTF match; guest changed. Sole cached full successor is active.

Target **kernel/sched (827 originals)**: last completed **562 compiled /209 own-body admitted /75 closure-complete**; compiler `1b25d387c`, image `4523b5a21be1`; delta−216/−42/−8. First stops:11 newly admitted/89 advanced (59 dependency,30 write-authority)/241 regressed. Own gains/losses:trace-forwarders2/0,instrumentation1/0,boot0/1,logic8/52. [Counts/classes](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/analysis.md). Incremental `fab7fa73a` refresh active after [checked preparation repair](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T055459Z/catalog-preparation.md); [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T062409Z/setup.md).

Completed scoped BusyBox `025403Z`: **538 compiled /100 own-body /18 closure of1,012**;80% gap792. Delta−338/−37/0. First stops:**1 newly admitted/7 advanced (6 real-storage,1 argument-authority)/441 regressed**. Original145:6 own;0 new/1 advanced/87 regressed. Scheduler own gains/losses:logic0/3,wrappers0/0. Causes:missing frame367(WK),dependency127,storage91(U). Uncompiled blockers:`preempt_schedule_common`821,`_raw_spin_unlock`714,`_raw_spin_unlock_irqrestore`682 (overlap). [Names/positions/owners](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-result/analysis.md). Cohort differs from full/runtime; admission adds no entry/cost credit.

Full-run failure ranking by normalized cause alone; idioms only in linked breakdowns.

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

Uncompiled `__traceiter_mmap_lock_released` blocks15,492 functions; missing `__ebpfos_bound_tp_func_mmap_lock_released` and `asm_exc_invalid_op` likewise15,492 each (overlap,SC). Real global callee bodies required; no placeholders. [Ranking/CSV](../../docs/history/wk-runs/wk-20261015T143402Z.md).

Link newly verified functions independently at each switch; bind callers directly, pending entries stay native. [209 admitted/562 compiled scheduler source inputs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/whole-module-inputs.md).

Cache:collector189.998GB/200GB; independent readback192.48GB before collection. Removed1.10GB pushed obsolete raw/preparation; active inputs retained. [Cache CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md), [removed paths](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/payload-retirement.md).

**Verifier limit caveat:** these WK images retain historical2,048 subprograms versus upstream256; counts do not establish upstream-budget admission. [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md). No limits changed.
Active BusyBox `20261016T055349Z`: compiler `523bda0f7`, image `4523b5a21be1`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T055349Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Serial queue: committedc6d99311d follows audited publication/retirement. [Request/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T055349Z-followup.md).

VFS core **fs/*.c (1,684 originals)**: one cached scoped run queued on compiler `c6d99311d`, image `4523b5a21be1`; compiled/own-body/closure pending. [Setup/CSV](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/setup.md).
