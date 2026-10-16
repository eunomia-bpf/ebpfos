# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (latest tested switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **140/827**:98 logic/42 probe stubs | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| Whole image (same RT switch) | **140/20,965**; all in kernel/sched | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| BusyBox paths | **8/1,012** | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |

One new logic entry joins139:140 active together;0 instrumentation gains/0 link losses. BusyBox membership stays8. Current individual hits and per-call cost remain unmeasured; one direct entry JMP, no per-call manager/lookup. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Whole image `143402Z`: **17,720 compiled /3,996 own-body admitted /2,017 closure-complete of20,965**. Compiler `2896cca7973c`, image `5b663475275d`. Delta: **−427/+299/−1,228**; own-body972 gains/673 losses, closure100 gains/1,328 losses. Canonical IR/source BTF match; verifier image changed, so no isolated rule attribution. Full-run BusyBox paths: **23/1,012 with closure**,80% gap787; overlapping blockers `__console_unlock`, `__die_body`, `__die_header`873 each. [Full analysis/counts/losses](../../docs/history/wk-runs/wk-20261015T143402Z.md). Full-run scheduler gains/losses:logic54/20,trace-forwarders40/0,instrumentation1/0; logic closure5/64. [Kind CSV](../../docs/history/wk-runs/wk-20261015T143402Z-delta-readback.md). Sole cached successor uses the queued packet-class guest; no new verdicts yet.

Target **kernel/sched (827 originals)**: last completed **562 compiled /209 own-body admitted /75 closure-complete**, compiler `1b25d387c`, image `4523b5a21be1`; delta−216/−42/−8. First stops:11 newly admitted/89 advanced (59 dependency,30 typed-write-authority)/241 regressed. Own gains/losses: trace-forwarding wrappers2/0; instrumentation1/0; boot wrappers0/1; scheduler logic8/52. [Counts/classes](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/analysis.md). The5024e1c03 refresh failed shared preparation before any root compile/KVM call:28 invalid declarations/one alias. The checked repair passes preparation in38.4s and retains all827 bodies; admission pending. [Failure, repair and controls](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/native-call-sites.md). The523bda0f7 cut passed native preparation/assembly but stopped at global SEQ_printf ABI import before root compilation; complete catalog-binding/unit-preparation repair now passes with827 real bodies; strict ABI negative control still refuses. No new root verdicts. [Repair/controls](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T055459Z/catalog-preparation.md). Failed attempt: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T055459Z/setup.md).

Completed scoped BusyBox `025403Z`: **538 compiled /100 own-body /18 closure of1,012 (1.78%)**;80% gap792. Delta−338/−37/0; own1 gain/38 losses, closure1 gain/1 loss. First stops: **1 newly admitted /7 advanced (6 real-storage,1 argument-authority) /441 regressed**. Original145:6 own-admitted;0 new/1 advanced/87 regressed. Scheduler subset:logic0 gains/3 losses; wrappers0/0. Top causes:missing frame input367(WK),dependency127,real storage91(U). Uncompiled blockers (overlapping):`preempt_schedule_common`821,`_raw_spin_unlock`714,`_raw_spin_unlock_irqrestore`682. [All names/positions/owners](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-result/analysis.md), [reporting correction](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-result/reporting-refresh.md). The frozen compiler/image differ from full-image and runtime cohorts; no entry/cost credit.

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

Uncompiled body `__traceiter_mmap_lock_released` blocks15,492 compiled functions; unavailable `__ebpfos_bound_tp_func_mmap_lock_released` and `asm_exc_invalid_op` also block15,492 each (overlapping,SC). Real global callee bodies are required; no placeholders. Named-body admission in failed loads remains separate from closure. [Complete ranking/CSV](../../docs/history/wk-runs/wk-20261015T143402Z.md).

Link each newly verified function independently at the next switch and publish all arrivals together; unresolved entries stay native. Current209 admitted/562 compiled scheduler source inputs remain available. [Inputs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/whole-module-inputs.md).

Cache:192.48GB/200GB last independent readback; persistent collector reports189.98GB and remains active. Removed1.10GB of pushed obsolete prep/raw, retaining active inputs. [Cache CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md), [removed paths](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/payload-retirement.md).

**Verifier limit caveat:** these WK images retain historical2,048 subprograms versus upstream256; counts do not establish upstream-budget admission. [Readback](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md). No limits changed.
Active BusyBox `20261016T055349Z`: compiler `523bda0f7`, image `4523b5a21be1`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T055349Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.
