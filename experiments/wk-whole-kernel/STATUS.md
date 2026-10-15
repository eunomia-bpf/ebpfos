# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **3/827** (RT execution image) | Not isolated for the three scheduler entries |
| BusyBox paths | **19/1,012 (1.88%)**; +1 direct member | RT randomize_page: **37.495–37.640 µs vs 0.340 µs native** (instrumented); PX2 fixtures below |

RT execution is a separate image/cohort from WK admission; 791 more BusyBox entry replacements reach 80%. PX2: 21 private body fixtures, zero real-entry credit; hot `strlen` 884.4 ns BPF /23.8 ns native. [Execution names/cost scopes](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Last completed whole-image run, historical pre-`215e` checker: **18,447 compiled / 3,274 own-body admitted / 3,015 closure-complete**, denominator **20,965**. Delta **+3/+39/+21** (own bodies 77 gained/38 lost; closures 48 gained/27 lost). BusyBox **62/1,012 (6.13%)** closed. Image `533673dfcfd0`, recipe `d406d0a20131`, real KVM, unchanged limits. Native bodies receive no eBPF credit; entry/replacement execution remains untested. [Full evidence/CSVs](../../docs/history/wk-runs/wk-20261013T221458Z.md). Historical frozen stock/L1: **13,964/2,922/2,711 →14,227/2,947/2,728 (+263/+25/+17)**, same configuration/limits; image/BTF delta, including other L1 changes. [Both-arm analysis/CSV](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md).
Whole-image compiler checkpoint `114931Z`: **18,147/20,965 originals compiled**, plus 528 auxiliaries; own-body/closure pending; repaired preparation cache and resumed 879 saved objects with frozen inputs. Named movement from `221458Z`: **20 gains/320 losses (−300; V 283/SC 37)**; different compiler/image/boundary, no isolated attribution. Whole-image BusyBox compilation 756/1,012. Leading uncompiled callee `fwnode_get_next_parent` blocks 7,746 originals (SC); source dependency counts are not verifier verdicts. [Checkpoint/delta/rank CSVs](../../docs/history/wk-runs/wk-20261014T114931Z-compiler-delta/analysis.md). Earlier `025937Z` used a retired image. [Frozen input evidence](../../docs/history/wk-runs/wk-20261014T025937Z-input-retirement.md).
Completed BusyBox `035022Z`: of the original145 regressions, **9 advanced phase /133 unchanged /3 changed stops of unestablished direction; none newly admitted**. [Commit/lane follow-up](../../docs/history/wk-runs/wk-scheduler-cut-20261015T052501Z/busybox-145-current.md).
Target **kernel/sched (827 originals)**: **518 compiled / 139 own-body admitted / 92 closure-complete**; compiler `43aef4705`, image `15098517ab8a`; VFS core (1684) follows. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-scheduler-cut-20261015T052501Z/analysis.md). Incremental refresh `20261015T065209Z` on P forwarding compiler `d1a93c1f6` /image `014ae4d3a577` is pending. [Setup](../../docs/history/wk-runs/wk-sched-forward-refresh-20261015T065209Z/setup.md). Combined P/U/V follow-up `6a6220e30` /image `88c947901ce9` is queued after the current result is pushed. VFS compiler checkpoint: **1,141/1,684**, own-body/closure pending; [causes/CSV](../../docs/history/wk-runs/wk-scheduler-cut-20261015T052501Z/vfs-compile/analysis.md).
Scoped open boundary BusyBox: **86/1,012 (8.50%) with closure**; compiled 821, own-body 98; failures by owner: V 544; P 172; SC 157; U 41. 80% gap 724; image `5b663475275d`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T035022Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 807→821 (14 gained/0 lost, net +14); own_body_admitted 94→98 (5 gained/1 lost, net +4); closure_complete 82→86 (5 gained/1 lost, net +4); differing inputs, no isolated attribution. First stops: 5 newly admitted; 27 later-phase (native-ABI12/btf_prototype8/assembly2/btf_prototype2/unresolved_symbol2/entry-trust1); 15 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T035022Z-result/first-stop-classes.csv). Path blockers (overlapping): `do_no_restart_syscall` 353 (not_checked); `_find_next_bit` 134 (not_checked); `_find_next_zero_bit` 131 (not_checked). Uncompiled callees: `__traceiter_cap_capable` 129 (SC); `__sprint_symbol` 128 (P/U/V/SC (callees)); `address_val` 128 (P/U/V/SC (callees)).
BusyBox worklist (`184705Z`): union **8,639 bodies +258 open targets**, 845 admitted; 7,775 missing (joint callees 5,913/SC 1,031/V 596/U 198/P 37), plus 19 native bodies. Recorded-graph 80% minimum: **7,227 repairs +248 bindings**. [Complete worklist/greedy analysis](../../docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/analysis.md).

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

Uncompiled callees ranked by compiled functions blocked (overlapping): `__const_udelay` 13398, `dr_node_release` 13385, `ktime_get_with_offset` 13384, `fwnode_property_read_int_array` 13383, `ktime_get_real_ts64` 13379 (SC). Closure requires every real eBPF dependency, including auxiliaries, to admit; open edges block it. Compressed full tables/idiom breakdown: `results/wk-history/wk-20261013T221458Z.tar.gz`. P9 caches remain. [Build retirement/CSV](../../docs/history/wk-runs/wk-build-retirement-20261014T2057Z.md): twelve top-level trees removed (1.03 GiB), plus [13 obsolete nested builds](../../docs/history/wk-runs/wk-nested-build-retirement-20261014T2105Z.md) (0.88 GiB); only the full/scoped active workspaces remain. Complete scoped builds retire after analysis/CSV push; active input aliases remain valid. Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --publish --kernel-build .build/wk-typed-store-20261014T092314Z/image --native-set experiments/p-asm-files/native-unused-followup-20261014.def --native-preparation-set .build/wk-whole-kernel/scoped-boundary-handoff-20261014/native-preparation.def --native-boundary-data results/wk-busybox-open-scope-20261014T093522Z/candidate-definition.json.gz --native-support results/wk-busybox-open-scope-20261014T093522Z`. Baseline preparation and real support bodies remain required.
