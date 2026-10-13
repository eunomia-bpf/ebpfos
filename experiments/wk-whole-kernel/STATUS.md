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

Last completed run: compiled **18430/20,965**; own-body admitted **3185/20,965**; closure-complete **2924/20,965**. All-eBPF boot/BusyBox untested. Compiler-marked native kfunc calls satisfy dependencies; native bodies receive no eBPF admission credit. BusyBox paths: **60/1,012 (5.93%) admitted with closure**; 80% target 810, gap 750. Largest path blockers (overlapping): `vma_interval_tree_augment_rotate` 844; `_find_next_bit` 843; `pcpu_next_md_free_region` 843. Recorded native imports satisfy dependencies; replacement/boot execution remains untested. Native-set callers without own-body admission (969): `dependency not compiled` 623 (P/U/V/SC (callees)); `types: LLVM ERROR: unresolved indirect call target set before BPF code generation` 139 (SC); `btf_prototype: arg## reference type('<symbol>') size cannot be determined: -#` 26 (V); `no_diagnostic` 19 (V); other causes 162. Compiler/image-context delta versus `wk-20261013T025513Z`: compiled -8 (7 gained/15 lost); own-body admitted -17 (101 gained/118 lost); closure-complete +48 (92 gained/44 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution. Admission-loss triage: 118 own-body, 44 closure (16 closure-only), 1 BusyBox closures. `no_diagnostic` 47 (V); `dependency closure incomplete` 16 (P/U/V/SC (callees)); `btf_prototype: Caller passes invalid args into func## ('<symbol>')` 13 (V). Named diagnostics and owners are in the analysis CSVs; causal commits remain unisolated.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `533673dfcfd0` KVM, limits unchanged. Own-body admission is named global-function success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. Compiler recipe `aa204a15a736`.

Initial compile-cache population: 16637.2s before reporting/audit; load cache lookups (including recovery): 0 hits / 17250 misses. Cached logs receive the same named-body/closure audit. Rerun `132940Z` changed the loader: content-keyed caching expects **0 of the prior 17,250 loads** to match. It and `134808Z` stopped at conflicting native definition `nop_func` (SC/P triage); successor `140427Z` keeps this image. Its frozen assembly report preserves the native declaration, and inventory completes with 21,626 rows; joined compilation is **18,435/20,965 originals +531 auxiliaries**, **+5 (13 gains/8 losses)** versus `084455Z`. Loss causes: DWARF-finalization crash 7 (WK triage), unresolved indirect call targets 1 (SC); causal commits unisolated. Preparation joined: **17,227 ready** (16,772 originals +455 auxiliaries), **1,738 dependency refusals**, **1 linked ABI failure (V)**; ready delta −23 versus `084455Z`. Actual load-cache lookups **0 hits /17,227 misses**; KVM is running. Admission/closure/BusyBox totals remain pending. [Preparation/CSV](../../docs/history/wk-runs/wk-20261013T140427Z-load-preparation.md). [Named compilation changes/CSV](../../docs/history/wk-runs/wk-20261013T140427Z-compile-delta.md). Scoped callback metadata repair: 7/7 paired host emitter controls recover with BTF and equal executable IR; U callback producer identified, next-boundary admission pending. [Repair/CSV](../../docs/history/wk-runs/wk-20261013T140427Z-callback-metadata.md). [Input context/CSV](../../docs/history/wk-runs/wk-20261013T132940Z-input-context.md); [inventory failure/CSV](../../docs/history/wk-runs/wk-20261013T132940Z-native-inventory.md).

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13184 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2184 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 288 | V |
| loop_bound: infinite loop detected at insn # | 193 | U |
| verifier_limit: The sequence of # jumps is too complex. | 136 | U |
| btf_prototype: Caller passes invalid args into func## ('<symbol>') | 132 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 120 | V |
| pointer_provenance: # invalid mem access '<symbol>' | 120 | V |
| verifier stopped without diagnostic | 109 | V |
| inline assembly: typed CPU/context storage binding required | 27 | U |
| codegen: unimplemented opcode | 0 | U |

Callees/bindings ranked by compiled functions blocked (overlapping): `__sort_r` 13370 (not compiled, SC); `do_swap` 13370 (not compiled, SC); `dr_node_release` 13370 (not compiled, SC); `fwnode_property_read_int_array` 13368 (not compiled, SC); `__next_mem_range` 13362 (not compiled, V). Unresolved extern bindings to compiled functions (SC): `native_apic_mem_eoi` 3; `nbcon_context_try_acquire` 3; `__nbcon_context_update_unsafe` 2.

Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. [Analysis/CSV](../../docs/history/wk-runs/wk-20261013T084455Z.md); full cause/idiom/callee breakdown and named flags: `results/wk-history/wk-20261013T084455Z.tar.gz`. Compressed P9 inputs remain; unused raw retires after the analysis/CSV push.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/p-native-source-prototypes-20261013/image --native-set /workspaces/repository/.build/p-native-source-prototypes-20261013/image/native-list/linux/ebpfos_native_set.def`.
