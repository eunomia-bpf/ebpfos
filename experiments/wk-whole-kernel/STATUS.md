# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **2/827 (0.24%)** (RT; −2) | RT two entries: **+230 to +320 ns** instrumented median difference |
| BusyBox paths | **13/1,012 (1.28%)** (RT; −4) | RT13 timed entries: median **+270 ns**, range **+30 to +1,950 ns**; maximum one sample/arm |

RT common-framework execution uses a separate image/cohort: isolated replacements, not a jointly replaced module. Earlier RT groups remain separate. PX2 existing `randomize_page`: complete-entry contrast +255–310 ns (separate one-CPU/TSC study; no added coverage). PX2 latest scheduler scalar-body fixture times63/135 admitted bodies:59 trivial/four nontrivial; generic scalar ABI, zero real-entry credit. PELT table recovery saves0.61–1.82 ns in paired fixture medians;52 object-pointer bodies remain untimed. [Body-cost scope/data](../proto/sched-body-cost/analysis.md). Direct scalar fixture: fixed/switchable same-JIT medians differ <0.005 ns (noise); zero real-entry credit. RT’s plain-direct-call coverage target remains open. [Execution names/cost scopes](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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
Whole-image compiler checkpoint `114931Z`: **18,147/20,965 originals compiled**, plus528 auxiliaries; preparation pass finished and **17,602 load candidates** entered verification (**453 exact reused /17,149 fresh planned**), own-body/closure totals pending. The same frozen compiler/driver resumes17,605 saved preparations after a metadata/command-reader repair;69 controls pass. [Recovery/data](../../docs/history/wk-runs/wk-preparation-resource-metadata-20261015.md). Named compilation delta from `221458Z`:20 gains/320 losses (−300; V283/SC37), different compiler/image/boundary. Whole-image BusyBox compilation756/1,012. Leading source uncompiled callee `fwnode_get_next_parent` blocks7,746 originals (SC); source reach is not a verifier verdict. [Compiler delta/ranks](../../docs/history/wk-runs/wk-20261014T114931Z-compiler-delta/analysis.md).
Completed BusyBox `20261015T085237Z`: of the original145 regressions, **6 newly admitted /41 advanced phase /4 regressed**; {'regressed': 4, 'changed stop; direction unestablished': 55, 'advanced phase': 41, 'position changed; direction unestablished': 19, 'unchanged first stop': 20, 'newly admitted': 6}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T085237Z-result/busybox-145.md).
Target **kernel/sched (827 originals)**: **560 compiled / 135 own-body admitted / 91 closure-complete**; compiler `024730ba1`, image `c431e6a202d5`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T093420Z/analysis.md). Delta compiled/own-body/closure: +0/+2/+1. First stops: 2 newly admitted /0 advanced phase /0 regressed. Closure changes: two gains/one loss (`wait_bit_init`, recorded event obligations);529 fresh image-matched verdicts. [Audit/names](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T093420Z/completion.md). Incremental compiler refresh `71713b575` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T103846Z/setup.md).
Active BusyBox `20261015T105555Z`: compiler `02e3cac51`, image `5b663475275d`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T105555Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.


Scoped open boundary BusyBox: **36/1,012 (3.56%) with closure**; compiled 823, own-body 85; failures by owner: P 364; V 354; SC 158; U 51. 80% gap 774; image `5b663475275d`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T085237Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 821→823 (3 gained/1 lost, net +2); own_body_admitted 98→85 (13 gained/26 lost, net -13); closure_complete 86→36 (0 gained/50 lost, net -50); 13 external input hashes unchanged; compiler/support/preparation changes, no isolated attribution. First stops: 13 newly admitted; 54 later-phase (btf_prototype42/no_diagnostic7/native-ABI3/btf_prototype1/native-ABI1); 165 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T085237Z-result/first-stop-classes.csv). Path blockers (overlapping): `do_no_restart_syscall` 841 (not_checked); `__ebpfos_bound_tp_func_mmap_lock_acquire_returned` 805 (unavailable body or binding); `__ebpfos_bound_tp_func_mmap_lock_released` 805 (unavailable body or binding). Uncompiled callees: `__traceiter_mmap_lock_acquire_returned` 805 (SC); `__traceiter_mmap_lock_released` 805 (SC); `__traceiter_mmap_lock_start_locking` 805 (SC). Regression audit:26 own losses (20 compiled-callee bindings/6 typed-memory),35 closure-only event losses. [Names/inputs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T085237Z-result/completion.md).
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
