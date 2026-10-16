# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (latest tested switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **139/827**:97 logic/42 probe stubs | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| Whole image (same RT switch) | **139/20,965**; all in kernel/sched | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |
| BusyBox paths | **8/1,012** (previous7) | Unmeasured for current independent objects | Unmeasured; one direct entry JMP |

Next switch adds all4 newly verified logic functions while135 stay linked:139 active together;0 instrumentation gains/0 losses. BusyBox7→8. Current individual hits, per-call cost and per-function differentials unmeasured. One direct entry JMP remains; no per-call manager/lookup. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Last completed run: compiled **17720/20,965**; own-body admitted **3996/20,965**; closure-complete **2017/20,965**. All-eBPF boot/BusyBox untested. Compiler-marked native kfunc calls satisfy dependencies; native bodies receive no eBPF admission credit. BusyBox paths: **23/1,012 (2.27%) admitted with closure**; 80% target 810, gap 787. Largest path blockers (overlapping): `__console_unlock` 873; `__die_body` 873; `__die_header` 873. Recorded native imports satisfy dependencies; replacement/boot execution remains untested.

BusyBox worklist (`184705Z`): **8,639 bodies +258 open targets; 845 own-body admitted**. Missing admission: **7,775** (P/U/V/SC (callees) 5,913; SC 1,031; V 596; U 198; P 37), plus 19 provided native bodies. Recorded-graph 80% minimum: **7,227 function repairs +248 bindings**. [Complete list/cause groups and greedy proof](../../docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/analysis.md).

Native-set callers without own-body admission (10156): `dependency not compiled` 4929 (P/U/V/SC (callees)); `types: LLVM ERROR: unresolved indirect call target set before BPF code generation` 1189 (SC); `btf_prototype: native argument pointee must be scalar or a scalar-only struct` 615 (V); `btf_prototype: arg## reference type('<symbol>') size cannot be determined: -#` 421 (V); other causes 3002. Compiler/image-context delta versus `wk-20261014T114931Z`: compiled -427 (270 gained/697 lost); own-body admitted +299 (972 gained/673 lost); closure-complete -1228 (100 gained/1328 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution. Admission-loss triage: 673 own-body, 1328 closure (1009 closure-only), 68 BusyBox closures. `dependency closure incomplete` 1009 (P/U/V/SC (callees)); `dependency not compiled` 415 (P/U/V/SC (callees)); `ownership: Unreleased reference id=# alloc_insn=#` 57 (U). Named diagnostics and owners are in the analysis CSVs; causal commits remain unisolated. Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `5b663475275d` KVM, limits unchanged. Own-body admission is named global-function success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. Compiler recipe `2896cca7973c`. Initial compile-cache population: 54098.9s before reporting/audit; load cache lookups (including recovery): 823 hits / 17136 misses. Cached logs receive the same named-body/closure audit.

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

Callees/bindings ranked by compiled functions blocked (overlapping): `__ebpfos_bound_tp_func_mmap_lock_released` 15492 (unavailable body or binding, SC); `__traceiter_mmap_lock_released` 15492 (not compiled, SC); `asm_exc_invalid_op` 15492 (unavailable body or binding, SC); `__ebpfos_bound_tp_func_console` 15491 (unavailable body or binding, SC); `__ebpfos_bound_tp_func_mmap_lock_acquire_returned` 15491 (unavailable body or binding, SC). Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. [Analysis/CSV](../../docs/history/wk-runs/wk-20261015T143402Z.md); full cause/idiom/callee breakdown and named flags: `results/wk-history/wk-20261015T143402Z.tar.gz`. Compressed P9 inputs remain; unused raw retires after the analysis/CSV push. Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/p-native-binding-bulk-20261014/abi-bulk/image --native-set /workspaces/repository/experiments/p-asm-files/native-abi-bulk-20261015.def`.

Active BusyBox `20261016T025403Z`: compiler `c7ed97a6e`, image `7619d6a242d9`; own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Root compilation: **538/1012**; 7 gains/345 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-compile/analysis.md). All345 compile losses share the missing-frame-input stop; original145 compiler losses62 (8 prior own-admitted). [Commit/lane handoff](../../docs/history/wk-runs/wk-busybox-145-compiler-20261016T0504Z/analysis.md).

Completed BusyBox `20261016T025403Z`: of the original145 regressions, **0 newly admitted /1 advanced phase /87 regressed**; {'unchanged first stop': 43, 'regressed': 87, 'changed stop; direction unestablished': 7, 'position changed; direction unestablished': 7, 'advanced phase': 1}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-result/busybox-145.md).

Target **kernel/sched (827 originals)**: **562 compiled / 209 own-body admitted / 75 closure-complete**; compiler `1b25d387c`, image `4523b5a21be1`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/analysis.md). Delta compiled/own-body/closure: -216/-42/-8. First stops: 11 newly admitted /89 advanced (59 dependency,30 typed-write-authority) /241 regressed. Own gains/losses: trace-forwarding wrappers 2/0; tracepoint/perf instrumentation 1/0; boot initstub wrappers 0/1; scheduler logic and initialization 8/52. Main compiler stop:234 missing native-frame inputs (195 logic/1 forwarder/38 instrumentation). Input fix advances234 but emits0:source/BPF target mismatch remains (SC/WK). [Replay/attribution](../../docs/history/wk-runs/wk-native-inline-stage-handoff-20261016T0434Z/analysis.md). Prep-only045609Z superseded before root compilation; P a9a211573 restores209 prior affected compilations (231/234 pass boundary), admission pending. Latest827-only cut is active. [P replay](../p-asm-files/native-reconcile-20261016/analysis.md). Incremental compiler refresh `5024e1c03` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/setup.md).

Scoped open boundary BusyBox: **18/1,012 (1.78%) with closure**; compiled 538, own-body 100; failures by owner: WK 367; V 274; U 130; P/U/V/SC (callees) 127; P 10; SC 4. 80% gap 792; image `7619d6a242d9`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 876→538 (7 gained/345 lost, net -338); own_body_admitted 137→100 (1 gained/38 lost, net -37); closure_complete 18→18 (1 gained/1 lost, net +0); differing inputs, no isolated attribution. First stops: 1 newly admitted; 7 later-phase (kernel-globals6/btf_prototype1); 441 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-result/first-stop-classes.csv). Scheduler subset: trace-forwarding wrappers 0 gained/0 lost; tracepoint/perf instrumentation 0 gained/0 lost; boot initstub wrappers 0 gained/0 lost; scheduler logic and initialization 0 gained/3 lost. Path blockers (overlapping): `do_no_restart_syscall` 928 (not_checked); `preempt_schedule` 821 (not_checked); `preempt_schedule_common` 821 (not compiled). Uncompiled callees: `preempt_schedule_common` 821 (WK); `_raw_spin_unlock` 714 (WK); `_raw_spin_unlock_irqrestore` 682 (WK).

Cache bound: **192.48GB/200GB** at04:25Z; collector active. Removed **1.10GB** of pushed obsolete prep/raw; current comparison/source inputs retained. [Cache bytes/CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md); [removal paths/CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/payload-retirement.md).

**Verifier limit caveat:** WK images retain historical2,048 subprograms versus upstream256; these counts do not establish upstream-budget admission. [Binary readbacks](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md), [current guest](../../docs/history/wk-runs/wk-btf-finalized-cpu-image-20261016T0307Z/analysis.md).

Linking: resolve verified functions independently at the next switch, publish all new members together, and keep unresolved entries native. No whole-module gate. Current WK retains209 own-admitted/562 compiled source inputs; RT uses a different image and checks actual entry contracts. [Inputs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/whole-module-inputs.md).
