# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | no | native | original native kfunc: _copy_from_user; caller prototype checks pending | P |
| `copy_from_kernel_nofault` | no | native | original native kfunc: copy_from_kernel_nofault; caller prototype checks pending | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | native | original native kfunc: __SCT__apic_call_read; caller prototype checks pending | SC |
| `__ebpfos_bound_apic_call_write` | no | native | original native kfunc: __SCT__apic_call_write; caller prototype checks pending | SC |
| `__mod_zone_page_state` | no | native | original native kfunc: __mod_zone_page_state; caller prototype checks pending | U |
| `_prb_read_valid` | no | native | original native kfunc: _prb_read_valid; caller prototype checks pending | U |
Pushed rules `b6e3c547e321`; verifier image `fb4facfe88af`; [scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Fixed selected-hub compiled/own-body/closure delta +0/+0/+0 (same image/BTF and hub population); 0 diagnostic changes. Measured hubs: _copy_from_user, copy_from_kernel_nofault, __ebpfos_bound_apic_call_read, __ebpfos_bound_apic_call_write, __mod_zone_page_state, _prb_read_valid; other rows retain their previous measurements. Full batch continues; four CPUs/4 GiB, unchanged limits.
<!-- END WK HUB BOARD -->

Last completed run: compiled **18438/20,965**; own-body admitted **3202/20,965**; closure-complete **2876/20,965**. All-eBPF boot/BusyBox untested. Compiler-marked native kfunc calls satisfy dependencies; native bodies receive no eBPF admission credit. BusyBox paths: **53/1,012 (5.24%) admitted with closure**; 80% target 810, gap 757. Largest path blockers (overlapping): `vma_interval_tree_augment_rotate` 849; `_find_next_bit` 848; `pcpu_next_md_free_region` 848. Recorded native imports satisfy dependencies; replacement/boot execution remains untested. Native-set callers without own-body admission (675): `dependency not compiled` 431 (P/U/V/SC (callees)); `types: LLVM ERROR: unresolved indirect call target set before BPF code generation` 99 (SC); `btf_prototype: Caller passes invalid args into func## ('<symbol>')` 28 (V); `codegen: only small returns supported` 9 (V); other causes 108. Compiler/image-context delta versus `wk-20261012T212637Z`: compiled +124 (125 gained/1 lost); own-body admitted -41 (47 gained/88 lost); closure-complete -29 (34 gained/63 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `11d33b167c3e` KVM, limits unchanged. Own-body admission is named global-function success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. Compiler recipe `80d5401cc09f`.

Initial compile-cache population: 18366.9s before reporting/audit; load cache lookups (including recovery): 0 hits / 17222 misses. Cached logs receive the same named-body/closure audit.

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

Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. [Analysis/CSV](../../docs/history/wk-runs/wk-20261013T025513Z.md); full cause/idiom/callee breakdown and named flags: `results/wk-history/wk-20261013T025513Z.tar.gz`. Compressed P9 inputs remain; unused raw retires after the analysis/CSV push.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /var/tmp/sc-global-scalar-20261013-final-image --native-set /workspaces/repository/.build/wk-whole-kernel/native-set-607840eab.def`.
