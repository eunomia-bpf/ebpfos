# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **4/827 (0.48%)** (RT inlined adapter) | RT four entries: **+155 to +1,105.5 ns** median whole-call delta |
| BusyBox paths | **17/1,012 (1.68%)** (RT; +3) | RT 16 timed entries: median **+250 ns**, range **+70 to +3,331 ns** (maximum: one sample/arm); one cost unavailable |

RT common-framework execution uses a separate image/cohort: isolated replacements, not a jointly replaced module. Earlier RT groups remain separate. PX2 existing `randomize_page`: complete-entry contrast +255–310 ns (separate one-CPU/TSC study; no added coverage). Direct scalar fixture: fixed/switchable same-JIT medians differ <0.005 ns (noise); zero real-entry credit. RT’s plain-direct-call coverage target remains open. [Execution names/cost scopes](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Last completed whole-image run, historical pre-`215e` checker: **18,447 compiled / 3,274 own-body admitted / 3,015 closure-complete**, denominator **20,965**. Delta **+3/+39/+21** (own bodies 77 gained/38 lost; closures 48 gained/27 lost). BusyBox **62/1,012 (6.13%)** closed. Image `533673dfcfd0`, recipe `d406d0a20131`, real KVM, unchanged limits. Native bodies receive no eBPF credit; this full run measured admission only. [Full evidence/CSVs](../../docs/history/wk-runs/wk-20261013T221458Z.md). Historical frozen stock/L1: **13,964/2,922/2,711 →14,227/2,947/2,728 (+263/+25/+17)**, same configuration/limits; image/BTF delta, including other L1 changes. [Both-arm analysis/CSV](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md).
Whole-image compiler checkpoint `114931Z`: **18,147/20,965 originals compiled**, plus 528 auxiliaries; **19,500/21,625 preparation rows processed**, including refusals ([progress CSV](../../docs/history/wk-runs/wk-20261014T114931Z-compiler-delta/load-preparation-progress.csv)); own-body/closure pending; repaired preparation cache and resumed 879 saved objects with frozen inputs. Named movement from `221458Z`: **20 gains/320 losses (−300; V 283/SC 37)**; different compiler/image/boundary, no isolated attribution. Whole-image BusyBox compilation 756/1,012. Leading uncompiled callee `fwnode_get_next_parent` blocks 7,746 originals (SC); source dependency counts are not verifier verdicts. [Checkpoint/delta/rank CSVs](../../docs/history/wk-runs/wk-20261014T114931Z-compiler-delta/analysis.md).
Completed BusyBox `035022Z`: of the original145 regressions, **9 advanced phase /133 unchanged /3 changed stops of unestablished direction; none newly admitted**. [Commit/lane follow-up](../../docs/history/wk-runs/wk-scheduler-cut-20261015T052501Z/busybox-145-current.md). The [14 scheduler members](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T074803Z/busybox-145-scheduler.md) now have 12 unchanged /1 position change /1 cause change of unestablished direction; one admits, under a different boundary.
Target **kernel/sched (827 originals)**: **560 compiled / 135 own-body admitted / 91 closure-complete**; compiler `ba37b2996`, image `88c947901ce9`; VFS core: **1,141/1,684 compiled /184 own /121 closed** ([separate completed cut](../../docs/history/wk-runs/wk-scheduler-cut-20261015T052501Z/analysis.md)). [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T074803Z/analysis.md). Delta compiled/own-body/closure: +19/-3/-1. First stops: 1 newly admitted /51 advanced phase (29 write-authority, 19 native-binding, 3 reference-ABI) /5 regressed; [names/owners](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T074803Z/completion.md). RT source inputs **135/135 retained**, including126 previously unavailable ([handoff](../../docs/history/wk-runs/wk-runtime-progress-20261015/source-handoff.md)); no new execution credit. Incremental compiler refresh `142aebf1e` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T084851Z/setup.md).
Active BusyBox `20261015T085237Z`: compiler `dc49e853b`, image `5b663475275d`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T085237Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.
Scoped open boundary BusyBox: **86/1,012 (8.50%) with closure**; compiled 821, own-body 98; failures by owner: V 544; P 172; SC 157; U 41. 80% gap 724; image `5b663475275d`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T035022Z-result/analysis.md). Whole-image boundary unchanged; execution uses the separate RT cohort above. Scoped cohort delta: compiled 807→821 (14 gained/0 lost, net +14); own_body_admitted 94→98 (5 gained/1 lost, net +4); closure_complete 82→86 (5 gained/1 lost, net +4); differing inputs, no isolated attribution. First stops: 5 newly admitted; 27 later-phase (native-ABI12/btf_prototype8/assembly2/btf_prototype2/unresolved_symbol2/entry-trust1); 15 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T035022Z-result/first-stop-classes.csv). Path blockers (overlapping): `do_no_restart_syscall` 353 (not_checked); `_find_next_bit` 134 (not_checked); `_find_next_zero_bit` 131 (not_checked). Uncompiled callees: `__traceiter_cap_capable` 129 (SC); `__sprint_symbol` 128 (P/U/V/SC (callees)); `address_val` 128 (P/U/V/SC (callees)).


Last completed full-run causes (historical pre-`215e`, ranked by normalized cause): [Scoped CSV categories](../../docs/history/wk-runs/wk-required-cause-csv-20261014.md) now retain mandatory zero rows; verdict delta +0/+0/+0.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13233 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2194 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 286 | V |
| loop_bound: infinite loop detected at insn # | 191 | U |
| koperation_registration: kfunc btf_id # is not registered as a KOperation | 126 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 124 | V |
| pointer_provenance: # invalid mem access 'mem_or_null' | 123 | V |
| verifier_limit: The sequence of # jumps is too complex. | 117 | U |
| pointer_provenance: # invalid mem access '<symbol>' | 115 | V |
| inline assembly: typed CPU/context storage binding required | 27 | U |
| codegen: unimplemented opcode | 0 | U |

Uncompiled callees ranked by compiled functions blocked (overlapping): `__const_udelay` 13398, `dr_node_release` 13385, `ktime_get_with_offset` 13384, `fwnode_property_read_int_array` 13383, `ktime_get_real_ts64` 13379 (SC). Closure requires every real eBPF dependency, including auxiliaries, to admit; open edges block it. Compressed full tables/idiom breakdown: `results/wk-history/wk-20261013T221458Z.tar.gz`. P9 caches remain; completed generated units retire after pushed analysis/CSVs. Existing whole-image PID2114752 continues with frozen inputs; no new whole-image batch. [Retirement receipts](../../docs/history/wk-runs/wk-build-retirement-20261014T2057Z.md).
