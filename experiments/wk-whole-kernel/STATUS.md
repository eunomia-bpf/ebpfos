# Whole-image batch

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

Last completed whole-image run, historical pre-`215e` checker: **18,447 compiled / 3,274 own-body admitted / 3,015 closure-complete**, denominator **20,965**. Delta **+3/+39/+21** (own bodies 77 gained/38 lost; closures 48 gained/27 lost). BusyBox **62/1,012 (6.13%)** closed. Image `533673dfcfd0`, recipe `d406d0a20131`, real KVM, unchanged limits. Native bodies receive no eBPF credit; entry/replacement execution remains untested. [Full evidence/CSVs](../../docs/history/wk-runs/wk-20261013T221458Z.md).
Whole-image compiler checkpoint `114931Z`: **18,147/20,965 originals compiled**, plus 528 auxiliaries; own-body/closure pending; repaired preparation cache and resumed 879 saved objects with frozen inputs. Named movement from `221458Z`: **20 gains/320 losses (−300; V 283/SC 37)**; different compiler/image/boundary, no isolated attribution. Whole-image BusyBox compilation 756/1,012. Leading uncompiled callee `fwnode_get_next_parent` blocks 7,746 originals (SC); source dependency counts are not verifier verdicts. [Checkpoint/delta/rank CSVs](../../docs/history/wk-runs/wk-20261014T114931Z-compiler-delta/analysis.md). Earlier `025937Z` used a retired image. [Frozen input evidence](../../docs/history/wk-runs/wk-20261014T025937Z-input-retirement.md).
Scoped open boundary BusyBox: **78/1,012 (7.71%) with closure**; compiled 756, own-body 93; failures by owner: V 579; SC 274; U 51; P 15. 80% gap 732; image `c64c4b98d385`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T125904Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 756→756 (0 gained/0 lost, net +0); own_body_admitted 93→93 (0 gained/0 lost, net +0); closure_complete 78→78 (0 gained/0 lost, net +0); differing inputs, no isolated attribution. Path blockers (overlapping): `do_no_restart_syscall` 375 (not_checked); `rcu_sr_normal_gp_cleanup_work` 186 (not_checked); `__ebpfos_bound_tp_func_mmap_lock_acquire_returned` 184 (unavailable body or binding). Uncompiled callees: `__traceiter_mmap_lock_acquire_returned` 184 (SC); `__traceiter_mmap_lock_released` 184 (SC); `__ebpfos_callback_43` 183 (V).
Pending scoped BusyBox: `20261014T144219Z` uses frozen compiler `7adc5a5f1`, P’s 1,595-entry bulk boundary and image `c481874c98ab`; preceding admitted support remains real eBPF and is reverified. Configuration and limits unchanged; whole-image inputs unchanged. [Launch/input CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T144219Z.md). Root compilation: **778/1012**; 22 gains/0 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T144219Z-compile/analysis.md).
Queued scoped follow-up: P’s 1,778-entry tracepoint image `1a673131a445`, compiler `583f59017`; waits for `144219Z` audit/publication. Same configuration/limits; current runs unchanged. [Input CSV/analysis](../../docs/history/wk-runs/wk-busybox-trace-bindings-queue-20261014.md).
BusyBox worklist (`184705Z`): union **8,639 bodies +258 open targets**, 845 admitted; 7,775 missing (joint callees 5,913/SC 1,031/V 596/U 198/P 37), plus 19 native bodies. Recorded-graph 80% minimum: **7,227 repairs +248 bindings**. [Complete worklist/greedy analysis](../../docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/analysis.md).

Last completed full-run causes (historical pre-`215e`, ranked by normalized cause):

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

Uncompiled callees ranked by compiled functions blocked (overlapping): `__const_udelay` 13398, `dr_node_release` 13385, `ktime_get_with_offset` 13384, `fwnode_property_read_int_array` 13383, `ktime_get_real_ts64` 13379 (SC). Closure requires every real eBPF dependency, including auxiliaries, to admit; open edges block it. Compressed full tables/idiom breakdown: `results/wk-history/wk-20261013T221458Z.tar.gz`. P9 caches remain; generated units retire after analysis/CSV push.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --publish --kernel-build .build/wk-typed-store-20261014T092314Z/image --native-set experiments/p-asm-files/native-unused-followup-20261014.def --native-preparation-set .build/wk-whole-kernel/scoped-boundary-handoff-20261014/native-preparation.def --native-boundary-data results/wk-busybox-open-scope-20261014T093522Z/candidate-definition.json.gz --native-support results/wk-busybox-open-scope-20261014T093522Z`. Baseline preparation and real support bodies remain required.
