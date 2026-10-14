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
Active BusyBox `200028Z`: compiler `140dbc3c1`, P's 5,526-entry image `51a53f1c3344`; compilation/own-body/closure pending, preceding audited eBPF support retained. Configuration/limits unchanged. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T200028Z.md), [image handoff](../../docs/history/wk-runs/wk-busybox-deeper-boundary-queue-20261014.md). Serial queue: [5,534/`4bdeb2c4f`](../../docs/history/wk-runs/wk-busybox-source-alias-queue-20261014.md) → [5,537/`302405e7a`](../../docs/history/wk-runs/wk-busybox-retained-aliases-queue-20261014.md), then same-image checks [V `497a71b63`](../../docs/history/wk-runs/wk-busybox-typed-field-inputs-queue-20261014.md) → [U `590769a2e`](../../docs/history/wk-runs/wk-busybox-source-write-spans-queue-20261014.md) → [SC `18f07c073`](../../docs/history/wk-runs/wk-busybox-native-source-effects-queue-20261014.md) → [SC `2976592d8`](../../docs/history/wk-runs/wk-busybox-duplicate-read-domains-queue-20261014.md) → [V `8a9d48686`](../../docs/history/wk-runs/wk-busybox-embedded-inputs-queue-20261014.md), then [5,574-entry image/same compiler](../../docs/history/wk-runs/wk-busybox-retain-frontier-queue-20261014.md) → [SC `4df444525`](../../docs/history/wk-runs/wk-busybox-live-argument-identities-queue-20261014.md) → [5,577-entry image/same compiler](../../docs/history/wk-runs/wk-busybox-live-retain-queue-20261014.md). Each waits for its predecessor's audited push/retirement.
Scoped open boundary BusyBox: **78/1,012 (7.71%) with closure**; compiled 778, own-body 93; failures by owner: V 571; SC 294; U 40; P 14. 80% gap 732; image `fd75117ab8d1`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T181433Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 778→778 (0 gained/0 lost, net +0); own_body_admitted 93→93 (0 gained/0 lost, net +0); closure_complete 78→78 (0 gained/0 lost, net +0); differing inputs, no isolated attribution. Path blockers (overlapping): `do_no_restart_syscall` 370 (not_checked); `_find_next_bit` 163 (not_checked); `preempt_schedule` 163 (not_checked). Uncompiled callees: `__sprint_symbol` 159 (P/U/V/SC (callees)); `bpf_address_lookup` 159 (P/U/V/SC (callees)); `bpf_ksym_find` 159 (P/U/V/SC (callees)).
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

Uncompiled callees ranked by compiled functions blocked (overlapping): `__const_udelay` 13398, `dr_node_release` 13385, `ktime_get_with_offset` 13384, `fwnode_property_read_int_array` 13383, `ktime_get_real_ts64` 13379 (SC). Closure requires every real eBPF dependency, including auxiliaries, to admit; open edges block it. Compressed full tables/idiom breakdown: `results/wk-history/wk-20261013T221458Z.tar.gz`. P9 caches remain. [Build retirement/CSV](../../docs/history/wk-runs/wk-build-retirement-20261014T2057Z.md): twelve inactive trees removed, 1.03 GiB retired; two real build trees remain. Complete scoped builds retire after analysis/CSV push; active input aliases remain valid.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --publish --kernel-build .build/wk-typed-store-20261014T092314Z/image --native-set experiments/p-asm-files/native-unused-followup-20261014.def --native-preparation-set .build/wk-whole-kernel/scoped-boundary-handoff-20261014/native-preparation.def --native-boundary-data results/wk-busybox-open-scope-20261014T093522Z/candidate-definition.json.gz --native-support results/wk-busybox-open-scope-20261014T093522Z`. Baseline preparation and real support bodies remain required.
