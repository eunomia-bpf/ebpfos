# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Linked in place (latest tested switch) | Running at real entry | Per-call cost against native |
|---|---|---|---|
| Target kernel/sched | **135/827**:93 logic/42 probe stubs | Unmeasured for independent objects | Unmeasured; one direct entry JMP |
| Whole image (same RT switch) | **135/20,965**; all in kernel/sched | Unmeasured for independent objects | Unmeasured; one direct entry JMP |
| BusyBox paths | **7/1,012** (previous10) | Unmeasured for independent objects | Unmeasured; one direct entry JMP |

Independent objects; all135 ready members switch together. Four names enter/four leave; net0. BusyBox links10→7. Current hits/full-call cost unmeasured; prior22/10 observations belong to the older object. One direct entry JMP remains; no per-call manager/lookup. Per-function differentials unmeasured. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Target **kernel/sched (827 originals)**: **778 compiled / 251 own-body admitted / 83 closure-complete**; compiler `80f88aaf6`, image `7619d6a242d9`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T013806Z/analysis.md). Delta compiled/own-body/closure: +0/-2/+0. First stops: 0 newly admitted /0 advanced phase /2 regressed. Own gains/losses: trace-forwarding wrappers 0/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 0/2. Incremental compiler refresh `1b25d387c` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/setup.md). [Scoped host-tool reuse/53 controls](../../docs/history/wk-runs/wk-host-tool-cache-context-20261016T0400Z/analysis.md); next-cycle adoption, no admission delta. Compiler-only checkpoint: **562/827** (1 gains/217 losses); own-body/closure pending. [CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/sched-compile/analysis.md). Missing frame-input class234 (196 logic/38 instrumentation;SC/WK):host fix advances234, emits0;target/ABI mismatch remains. [Handoff/CSV](../../docs/history/wk-runs/wk-native-inline-stage-handoff-20261016T0434Z/analysis.md).

Linking: independently resolve each verified function at the next switch; publish all new members together, leave unresolved functions native, and bind callers directly. Whole-module completion never gates publication. [251 retained inputs/12 closed names absent from prior linked set](../../docs/history/wk-runs/wk-on-demand-link-20261016T0345Z/analysis.md):different images; entry verification pending.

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

Cache bound: **192.48GB/200GB** at04:25Z; collector active. Published013806Z units/load objects/build retired; replay inputs retained. [Bytes/CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md); [cleanup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/setup.md).
Active BusyBox `20261016T025403Z`: compiler `c7ed97a6e`, image `7619d6a242d9`; own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Root compilation: **538/1012**; 7 gains/345 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-compile/analysis.md).
Completed BusyBox `20261015T235314Z`: original145: **15 own-admitted;0 newly admitted /1 advanced /12 regressed**;111 unchanged,21 unordered cause/position changes. [Attribution/current stops](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T235314Z-result/busybox-145.md).
Scoped open boundary BusyBox: **876 compiled /137 own-body /18 closure of1,012 (1.78%)**;80% gap792. Net+93/−17/0; own2 gains/19 losses; closure unchanged. First stops:**2 newly admitted /104 advanced (89 indirect,7 binding,6 BTF,1 argument-ABI,1 native-ABI) /81 regressed**. Scheduler subset:logic0 gains/11 losses; wrappers0/0. Top causes:ownership121,live storage113,caller contracts76. Overlapping blockers:unchecked `do_no_restart_syscall`953;uncompiled `rep_movs_alternative`944, `__ebpfos_asm_role___get_user_nocheck_8_u_`937, `__filename_parentat`937. [Counts,positions,81-owner/input handoff](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T235314Z-result/completion.md). No entry/cost credit.

[Finalized guest handoff/CSV](../../docs/history/wk-runs/wk-btf-finalized-cpu-image-20261016T0307Z/analysis.md):7,321 IDs booted;24,617 native contracts preserved; queued serially, no new admission/entry credit.
