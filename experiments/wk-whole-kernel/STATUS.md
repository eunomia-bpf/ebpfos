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

**Verifier limit caveat:** WK images retain historical2,048 subprograms versus upstream256; these counts do not establish upstream-budget admission. [Binary readbacks](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md), [current guest](../../docs/history/wk-runs/wk-btf-finalized-cpu-image-20261016T0307Z/analysis.md).

Whole image completed `114931Z`: **18,147 compiled /3,697 own-body admitted /3,245 closure-complete of20,965**; compiler `beb8d3f0ea2d`, image `2ffcf02c2e54`. [Counts/delta](../../docs/history/wk-runs/wk-20261014T114931Z.md). Sole full batch `143402Z`: **17,720 originals +501 auxiliaries compiled** on `2896cca7973c`, image `5b663475275d`; own-body/closure pending. No matching-image production baseline. Top compiler stops:indirect2,092/native-address485(SC). [Compiler checkpoint](../../docs/history/wk-runs/wk-20261015T143402Z.md). Current compile-only stops:CPU/context assembly22, POP64r22, unsupported LLVM opcode4;256 emitted-callee preparation refusals.

Target **kernel/sched (827 originals)**: **562 compiled / 209 own-body admitted / 75 closure-complete**; compiler `1b25d387c`, image `4523b5a21be1`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/analysis.md). Delta compiled/own-body/closure: -216/-42/-8. First stops: 11 newly admitted /89 advanced (59 dependency,30 typed-write-authority) /241 regressed. Own gains/losses: trace-forwarding wrappers 2/0; tracepoint/perf instrumentation 1/0; boot initstub wrappers 0/1; scheduler logic and initialization 8/52. Main compiler stop:234 missing native-frame inputs (195 logic/1 forwarder/38 instrumentation). Input fix advances234 but emits0:source/BPF target mismatch remains (SC/WK). [Replay/attribution](../../docs/history/wk-runs/wk-native-inline-stage-handoff-20261016T0434Z/analysis.md). Prep-only045609Z superseded before root compilation; P a9a211573 restores209 prior affected compilations (231/234 pass boundary), admission pending. Latest827-only cut is active. [P replay](../p-asm-files/native-reconcile-20261016/analysis.md). Incremental compiler refresh `5024e1c03` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/setup.md).

Linking: resolve verified functions independently at the next switch, publish all new members together, and keep unresolved entries native. No whole-module gate. Current WK retains209 own-admitted/562 compiled source inputs; RT uses a different image and checks actual entry contracts. [Inputs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/whole-module-inputs.md).

Completed full run, cause-only ranking; idioms in linked breakdowns.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9503 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2125 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 769 | V |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 531 | V |
| other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 375 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 280 | V |
| native-boundary: source ABI differs from matching-image FUNC_PROTO | 266 | P |
| lock_state: libbpf: extern (func ksym) '<symbol>': not found in kernel or module BTFs | 264 | U |
| other: # type=scalar expected=fp | 239 | V |
| inline assembly: typed CPU/context storage binding required | 27 | U |
| codegen: unimplemented opcode | 0 | U |

Compiled functions blocked by uncompiled callees (overlapping): `fwnode_get_next_parent`8,072; `fwnode_count_parents`, `fwnode_full_name_string`, `fwnode_get_nth_parent`, `fwnode_string`8,055 each(SC). Real internal bodies required; unavailable dependencies receive no placeholders.

Cache bound: **192.48GB/200GB** at04:25Z; collector active. Removed **1.10GB** of pushed obsolete prep/raw; current comparison/source inputs retained. [Cache bytes/CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md); [removal paths/CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T051102Z/payload-retirement.md).
Active BusyBox `20261016T025403Z`: compiler `c7ed97a6e`, image `7619d6a242d9`; own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Root compilation: **538/1012**; 7 gains/345 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-compile/analysis.md). All345 compile losses share the missing-frame-input stop; original145 compiler losses62 (8 prior own-admitted). [Commit/lane handoff](../../docs/history/wk-runs/wk-busybox-145-compiler-20261016T0504Z/analysis.md).
Completed BusyBox `20261015T235314Z`: original145: **15 own-admitted;0 newly admitted /1 advanced /12 regressed**;111 unchanged,21 unordered cause/position changes. [Attribution/current stops](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T235314Z-result/busybox-145.md).
Scoped open boundary BusyBox: **876 compiled /137 own-body /18 closure of1,012 (1.78%)**;80% gap792. Net+93/−17/0; own2 gains/19 losses; closure unchanged. First stops:**2 newly admitted /104 advanced (89 indirect,7 binding,6 BTF,1 argument-ABI,1 native-ABI) /81 regressed**. Scheduler subset:logic0 gains/11 losses; wrappers0/0. Top causes:ownership121,live storage113,caller contracts76. Overlapping blockers:unchecked `do_no_restart_syscall`953;uncompiled `rep_movs_alternative`944, `__ebpfos_asm_role___get_user_nocheck_8_u_`937, `__filename_parentat`937. [Counts,positions,81-owner/input handoff](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T235314Z-result/completion.md). No entry/cost credit.

[Finalized guest handoff/CSV](../../docs/history/wk-runs/wk-btf-finalized-cpu-image-20261016T0307Z/analysis.md):7,321 IDs booted;24,617 native contracts preserved; queued serially, no new admission/entry credit.
