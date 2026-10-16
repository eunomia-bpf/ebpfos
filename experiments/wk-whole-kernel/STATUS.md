# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **0 complete modules**;22/827 previously observed; latest hit count unmeasured | Observer-free switch unmeasured; earlier body-span gaps −170 to +845 ns; binding jump excluded |
| BusyBox paths | **10/1,012 previously observed**; latest hit count unmeasured | Observer-free switch unmeasured; earlier body-span gaps −130 to +50 ns; binding jump excluded |

Partial group135 (93 logic/42 probes),observers0:540 entry/prefix records match;23 native callers reach JMP. New hits/full-call costs unmeasured. Earlier observer cohort reached22 logic/10 trace members; body spans exclude binding/full-call costs. Two hooks matched four comparisons;133 lack a function differential. [Execution/costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

**Verifier limit caveat:** measured images `5b663475275d`, `b2893972db36`, `761ef67f61c9`, `7619d6a242d9` retain historical2,048 subprograms; upstream parent256. [Binary evidence](../../docs/history/wk-runs/wk-subprogram-limit-readback-20261016T0033Z.md). Complete827-module stock-limit verification remains open.

Whole image completed `114931Z`: **18,147 compiled /3,697 own-body admitted /3,245 closure-complete of20,965**; compiler `beb8d3f0ea2d`, image `2ffcf02c2e54`. [Counts/delta](../../docs/history/wk-runs/wk-20261014T114931Z.md). Sole full batch `143402Z`: **17,720 originals +501 auxiliaries compiled** on `2896cca7973c`, image `5b663475275d`; own-body/closure pending. No matching-image production baseline. Top compiler stops:indirect2,092/native-address485(SC). [Compiler checkpoint](../../docs/history/wk-runs/wk-20261015T143402Z.md). Current compile-only stops:CPU/context assembly22, POP64r22, unsupported LLVM opcode4;256 emitted-callee preparation refusals.

Target **kernel/sched (827 originals)**: **778 compiled / 251 own-body admitted / 83 closure-complete**; compiler `80f88aaf6`, image `7619d6a242d9`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T013806Z/analysis.md). Delta compiled/own-body/closure: +0/-2/+0. First stops: 0 newly admitted /0 advanced phase /2 regressed. Own gains/losses: trace-forwarding wrappers 0/0; tracepoint/perf instrumentation 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 0/2. Incremental compiler refresh `1b25d387c` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261016T032528Z/setup.md).

Whole-module link:827 originals +4 supports are one source unit;8 real storage/capture obligations still stop codegen. Compiled/verified/active complete modules:0/0/0. Ordinary native linking after verification remains pending. [RT frontier](../../docs/history/wk-runs/wk-runtime-progress-20261015/whole-module-progress-0200.md).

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

Cache bound: **191.43GB/200GB** by independent clean du at03:29Z; persistent collector active; workspace60% used. [Bound/CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md). Retired9 published payloads/221.20MB; removed completed000746Z bootstrap7 files/links,4.55MB; retired completed013806Z units/load objects/build (two final paths,8KB); active inputs retained. [Cleanup/CSV](../../docs/history/wk-runs/wk-bootstrap-retirement-20261016T0213Z.md).
Active BusyBox `20261016T025403Z`: compiler `c7ed97a6e`, image `7619d6a242d9`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.
Completed BusyBox `20261015T235314Z`: original145: **15 own-admitted;0 newly admitted /1 advanced /12 regressed**;111 unchanged,21 unordered cause/position changes. [Attribution/current stops](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T235314Z-result/busybox-145.md).
Compiler handoff: U writer pairing admits9/advances3 (original145:3/2); P preserves18 iterator bindings across image IDs. Production deltas pending. [Named frontier/CSV](../../docs/history/wk-runs/wk-compiler-frontier-readback-20261016T0048Z/analysis.md). [Kind correction/SC worklist](../../docs/history/wk-runs/wk-scheduler-kind-split-20261016T0230Z/analysis.md):29 trace dispatchers excluded from logic; own gains unchanged.
Scoped open boundary BusyBox: **876 compiled /137 own-body /18 closure of1,012 (1.78%)**;80% gap792. Net+93/−17/0; own2 gains/19 losses; closure unchanged. First stops:**2 newly admitted /104 advanced (89 indirect,7 binding,6 BTF,1 argument-ABI,1 native-ABI) /81 regressed**. Scheduler subset:logic0 gains/11 losses; wrappers0/0. Top causes:ownership121,live storage113,caller contracts76. Overlapping blockers:unchecked `do_no_restart_syscall`953;uncompiled `rep_movs_alternative`944, `__ebpfos_asm_role___get_user_nocheck_8_u_`937, `__filename_parentat`937. [Counts,positions,81-owner/input handoff](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T235314Z-result/completion.md). No entry/cost credit.

[Finalized guest handoff/CSV](../../docs/history/wk-runs/wk-btf-finalized-cpu-image-20261016T0307Z/analysis.md):7,321 IDs booted;24,617 native contracts preserved; queued serially, no new admission/entry credit.
