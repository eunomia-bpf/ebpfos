# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (latest tested switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **225/827**;180 logic/42 instrumentation/3 forwarders | 55 originals observed (267-entry cohort) | Current unmeasured; task_woken_rt:80→150/140ns (224 cohort) |
| VFS core fs/*.c | **5/1,684** | 4 observed (267-entry cohort) | Unmeasured per function |
| Whole image (same scoped switch) | **267/20,965**;225 scheduler/42 other modules | 85 observed (267-entry cohort) | 267 cohort unmeasured; separate memory entry30→40/30ns by branch (observed) |
| BusyBox paths | **68/1,012** | 55 members observed (267-entry cohort) | Unmeasured per function |

Installed:SCH267;12 logic/0 wrapper arrivals versus255. EV267 observes85 total/55 scheduler originals/55 canonical BusyBox members/4 VFS;6 of13 arrivals sinceEV254 execute. Ordinary BusyBox0.946–1.018×/accounting1.310–1.595×native are workload ratios; RR ranking reverses across repeats. Whole-cohort per-call costs remain unmeasured. Older224 scheduler and separate memory30→40/30ns observed spans retain their contexts. [Execution/cost readback](../../docs/history/wk-runs/wk-runtime-progress-20261015/ev267-readback.md).
RT retains267 across cold-refusal repair,0 arrivals/losses;4,074 entry checks and complete BusyBox blocks pass. Its repair adds no counter/timing study; EV267 above uses separate matching-image guests. [RT result/CSVs](../rt-live/cold-resident-analysis.md).
RT independent-export linking keeps267 together (225 scheduler/42 elsewhere;68 canonical BusyBox members), unchanged count. Cold symbol resolution accepts an unchanged-body update with different local BTF IDs2/63 and distinct JIT targets; the final loaded incompatible-prototype control still refuses EPROTOTYPE. Main normal/forced KVM restores267/passes4,074 byte checks and every complete BusyBox body matches separate native. All267 rebased text/authority tables stay identical. No new source body, timing or call-path instruction; source hits/state differentials/costs remain unmeasured. [RT evidence/CSVs](../rt-live/export-symbol-analysis.md).
<!-- END WK REAL ENTRY -->

<!-- WK HUB BOARD -->
Six scoped hub bodies:delta+0/+0/+0; [evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md).
<!-- END WK HUB BOARD -->

Whole image `143402Z`: **17,720 compiled /3,996 own-body admitted /2,017 closure-complete of20,965**; compiler `2896cca7973c`, image `5b663475275d`. Delta **−427/+299/−1,228**; own972 gains/673 losses. Full-run BusyBox closure23/1,012;80% gap787. Scheduler own gains/losses:logic54/20,trace-forwarders40/0,instrumentation1/0. [Counts/classes/delta](../../docs/history/wk-runs/wk-20261015T143402Z.md), [kind split](../../docs/history/wk-runs/wk-20261015T143402Z-delta-readback.md). Canonical IR/BTF match; guest changed. Sole cached full successor is active.

Target **kernel/sched (827 originals)**: **778 compiled / 283 own-body admitted / 80 closure-complete**; compiler `019a98d3d`, image `4523b5a21be1`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T100321Z/analysis.md). Delta compiled/own-body/closure: +0/+1/+0. First stops:1 new,0 established phase advances/regressions;29 changed with direction unknown,797 unchanged. Own gains/losses: trace-forwarding wrappers 0/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 1/0. Exact inputs:all530 unchanged pairs reused;246 changed ELFs checked. Logic gain:account_system_index_time; wrappers0/losses0. [Independent join/cache](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T100321Z/joined-readback.md). Incremental compiler refresh `ef6e9cbc0` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T110548Z/setup.md).

PX2 matched two-pass recipe: **778 compiled;150→272 own-body**,82 logic/39 trace-forwarder/1 init-wrapper gains,0 losses. Preparation differs from ordinary WK282 and the separate incremental five-rule283 census; no combined gain or link credit. Fixture check costs are not original-body/native costs. Raw retired; [source-table validation/limits](../../docs/history/wk-runs/wk-sched-checks-readback-20261016T0701Z/matched-readback.md). Completed scoped BusyBox `055349Z`: **877 compiled /169 own-body /20 closure of1,012**;80% gap790. Delta **+339/+69/+2** (own70 gains/1 loss; closure3/1). First stops: **70 new/417 advanced (305 native-frame,85 dependency,20 argument ABI,7 authority)/8 regressed**. Original145:13 new/81 advanced/0 regressed. Scheduler logic19 gained/0 lost; wrappers0/0. Uncompiled blockers:`__ebpfos_asm_role___get_user_nocheck_8_u_`,`__filename_parentat`,`__mmdrop`:925 roots each (overlap). [Names/classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T055349Z-result/analysis.md). Different compiler/image context; no isolated attribution or execution credit.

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

Uncompiled `__traceiter_mmap_lock_released` blocks15,492 functions; missing `__ebpfos_bound_tp_func_mmap_lock_released` and `asm_exc_invalid_op` likewise15,492 each (overlap,SC). Real global callee bodies required; no placeholders. [Ranking/CSV](../../docs/history/wk-runs/wk-20261015T143402Z.md). Link newly verified functions independently at each switch; bind callers directly, pending entries stay native. [282 admitted/778 compiled scheduler source inputs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T084732Z/whole-module-inputs.md). Cache:collector190.00GB/200GB; independent readback192.48GB before collection. Completed VFS/scheduler builds and replay scratch retired after push; active inputs retained. [Cache CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md), [removed paths](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/payload-retirement.md).

**Verifier limit caveat:** these WK images retain historical2,048 subprograms versus upstream256; counts do not establish upstream-budget admission. [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md). No limits changed.
Active BusyBox `084744Z`: compiler `66e325660`, image `4523b5a21be1`; **898/1,012 compiled (+21/0)**, own-body/closure pending. [Compile worklist](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z-compile/analysis.md). Real support/configuration retained. One [coalesced successor](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T084744Z-followup.md) uses the [registered7371-ID callback image](../../docs/history/wk-runs/wk-btf-finalized-callback-image-20261016T1052Z.md) after audit/push/retirement.

VFS core **fs/*.c (1,684 originals)**: **1,518 compiled /258 own-body /94 closure**; compiler `c6d99311d`, image `4523b5a21be1`. Cache:57 reused/1,233 fresh KVM. Causes:dependency349, component ABI219, storage98. Uncompiled `___d_drop`446/`free_vfsmnt`378/`alloc_vfsmnt`181 roots (overlap). BusyBox subset260/24/2 of287; `___d_drop`83 paths. [One-shot counts/classes/blockers](../../docs/history/wk-runs/wk-vfs-core-once-20261016T063735Z/joined-readback.md). Admission adds0 linked entries; no repeat scheduled.
