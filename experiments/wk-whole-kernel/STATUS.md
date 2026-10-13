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

Last completed run: compiled **18438/20,965**; own-body admitted **3202/20,965**; closure-complete **2876/20,965**. All-eBPF boot/BusyBox untested. Compiler-marked native kfunc calls satisfy dependencies; native bodies receive no eBPF admission credit. BusyBox paths: **53/1,012 (5.24%) admitted with closure**; 80% target 810, gap 757. Largest path blockers (overlapping): `vma_interval_tree_augment_rotate` 849; `_find_next_bit` 848; `pcpu_next_md_free_region` 848. Recorded native imports satisfy dependencies; replacement/boot execution remains untested. Native-set callers without own-body admission (675): `dependency not compiled` 431 (P/U/V/SC (callees)); `types: LLVM ERROR: unresolved indirect call target set before BPF code generation` 99 (SC); `btf_prototype: Caller passes invalid args into func## ('<symbol>')` 28 (V); `codegen: only small returns supported` 9 (V); other causes 108. Compiler/image-context delta versus `wk-20261012T212637Z`: compiled +124 (125 gained/1 lost); own-body admitted -41 (47 gained/88 lost); closure-complete -29 (34 gained/63 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution.

Loss triage (V): 64 entry-argument stops before body checking; 22 nullable BTF-pointer access rejections; 2 nullable-pointer arithmetic rejections. The CSV names all 88 losses, including all 63 closure losses and both BusyBox losses (`irq_enter_rcu`, `memalloc_apply_gfp_scope`). No causal commit attribution across changed compiler/image inputs. [Automatic named-loss publication controls/CSV](../../docs/history/wk-runs/wk-automatic-loss-feedback-20261013.md) reproduce these losses with 26 host tests. Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `11d33b167c3e` KVM, limits unchanged. Own-body admission is named global-function success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. Compiler recipe `80d5401cc09f`.

Initial compile-cache population: 18366.9s before reporting/audit; load cache lookups (including recovery): 0 hits / 17222 misses. Cached logs receive the same named-body/closure audit. Content-keyed load caching is active. Active image `533673dfcfd0`: expected reuse **0 of the prior 17,222 loads**, since their image was `11d33b167c3e`; exact same-image objects remain eligible on later reruns. Active compilation checkpoint `084455Z`: **18,430/20,965 originals**, 534 auxiliaries; compiler/native-image context delta versus `025513Z` **−8 (7 gained/15 lost; 7 native-body exclusions)**. Own-body/closure and BusyBox verdicts remain pending. [Named compilation changes and CSVs](../../docs/history/wk-runs/wk-20261013T084455Z-compile-context.md). [Cache/loss attribution and CSVs](../../docs/history/wk-runs/wk-admission-losses-20261013.md).

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13212 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2201 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 355 | V |
| loop_bound: infinite loop detected at insn # | 199 | U |
| verifier_limit: The sequence of # jumps is too complex. | 178 | U |
| btf_prototype: Caller passes invalid args into func## ('<symbol>') | 175 | V |
| pointer_provenance: # invalid mem access 'scalar' | 139 | V |
| pointer_provenance: # invalid mem access '<symbol>' | 121 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 118 | V |
| inline assembly: typed CPU/context storage binding required | 27 | U |
| codegen: unimplemented opcode | 0 | U |

Callees/bindings ranked by compiled functions blocked (overlapping): `dr_node_release` 13387 (not compiled, SC); `fwnode_property_read_int_array` 13385 (not compiled, SC); `do_swap` 13382 (not compiled, SC); `fwnode_get_next_child_node` 13380 (not compiled, SC); `__next_mem_range` 13379 (not compiled, V).

Active preparation complete: **17,250 KVM candidates** (16,792 originals/458 auxiliaries), 1,685 dependency-not-compiled stops, 29 linked failures: missing direct-call debug location 28 (U triage), argument ABI 1 (V). Cache 0 reused on the fixed new image; full admission/closure/BusyBox pending. [Preparation analysis/CSVs](../../docs/history/wk-runs/wk-20261013T084455Z-load-preparation.md).

Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. [Analysis/CSV](../../docs/history/wk-runs/wk-20261013T025513Z.md); full cause/idiom/callee breakdown and named flags: `results/wk-history/wk-20261013T025513Z.tar.gz`. Compressed P9 inputs remain; unused raw retires after the analysis/CSV push.

Rerun: `python3 experiments/wk-whole-kernel/run.py --jobs 4 --batch-size 128 --watch --publish --load-jobs 6 --kernel-build /workspaces/repository/.build/p-native-source-prototypes-20261013/image --native-set /workspaces/repository/.build/p-native-source-prototypes-20261013/image/native-list/linux/ebpfos_native_set.def`.
