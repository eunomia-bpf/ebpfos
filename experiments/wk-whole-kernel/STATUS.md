# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | yes | admitted | later loaded-body barrier: other | P |
| `copy_from_kernel_nofault` | yes | not checked | verifier_limit: The sequence of # jumps is too complex. | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | not compiled | binding unavailable: cyclic_or_deep_value_flow, memory_flow, mutable_memory, parameter_flow, unassociated_key_memory_write, unassociated_update_sites, unattributed_memory_writes, unavailable_return_effect, unbounded_frozen_integer, unresolved_field_write, unresolved_value | SC |
| `__ebpfos_bound_apic_call_write` | no | not compiled | binding unavailable: cyclic_or_deep_value_flow, memory_flow, mutable_memory, parameter_flow, unassociated_key_memory_write, unassociated_update_sites, unattributed_memory_writes, unavailable_return_effect, unbounded_frozen_integer, unresolved_field_write, unresolved_value | SC |
| `__mod_zone_page_state` | yes | rejected | pointer_provenance: # invalid mem access 'mem_or_null' | U |
| `_prb_read_valid` | yes | rejected | pointer_provenance: # pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | U |
Pushed rules `c84bd360cf65`; verifier image `9534c876d19e`; [scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T213945705311Z.md). Fixed selected-hub compiled/own-body/closure delta +0/+0/+0 (same image/BTF and hub population); 0 diagnostic changes. Measured hubs: _copy_from_user, copy_from_kernel_nofault, __ebpfos_bound_apic_call_read, __ebpfos_bound_apic_call_write, __mod_zone_page_state, _prb_read_valid; other rows retain their previous measurements. Full batch continues; four CPUs/4 GiB, unchanged limits.
<!-- END WK HUB BOARD -->

Last completed run: compiled **18309/20,965**; own-body admitted **3184/20,965**; closure-complete **2872/20,965**. All-eBPF boot/BusyBox untested. BusyBox paths: **53/1,012 (5.24%) admitted with closure**; 80% target 810, gap 757. Largest path blockers (overlapping): `vma_interval_tree_augment_rotate` 851; `_find_next_bit` 850; `pcpu_next_md_free_region` 850. Recorded native imports satisfy dependencies; replacement/boot execution remains untested. Compiler/image-context delta versus `wk-20261012T115821Z`: compiled +22 (22 gained/0 lost); own-body admitted +5 (6 gained/1 lost); closure-complete -1 (0 gained/1 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution. Sole admission/closure loss: `tk_xtime_add`, infinite loop at instruction 34 (U); [named delta/CSV](../../docs/history/wk-runs/wk-20261012T163930Z-completed-name-delta.md). Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `9534c876d19e` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed rerun: 16606.4s before reporting/audit; cache load lookups: 13 hits / 18829 misses. Recovery can repeat lookups; guest retries reuse their selected inputs. Cached raw logs undergo the same named-body/closure audit.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13165 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2206 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 359 | V |
| loop_bound: infinite loop detected at insn # | 192 | U |
| verifier_limit: The sequence of # jumps is too complex. | 178 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 132 | V |
| pointer_provenance: # invalid mem access 'scalar' | 130 | V |
| offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 110 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 102 | V |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 86 | P |
| inline assembly: opcode=STI; effect instruction requires its lowering: STI | 42 | P |
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `__const_udelay` 13269 (not compiled, SC); `dr_node_release` 13269 (not compiled, SC); `ktime_get_with_offset` 13268 (not compiled, SC); `fwnode_property_read_int_array` 13267 (not compiled, SC); `do_swap` 13264 (not compiled, SC).

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause/idiom/callee rankings and named gradient flags: `results/wk-history/wk-20261012T163930Z.tar.gz`; actual compiler/KVM payloads remain in compressed P9 records. After pushed analysis/CSV, unused raw retires; consumed compressed cache/replay inputs and comparison tables remain.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/sc-fixed-memory/image`.

Declared native set: **169 functions**; active sole wave `wk-20261012T212637Z` uses eleven registered imports, image `fb4facfe88af`, frozen list from pin `120db2307`, matching libbpf, four CPUs/4096 MiB and unchanged limits. Preparation records 393 direct native edges across 344 callers, including 21 BusyBox callers; all 20,965 original names remain. Compilation is running; native-aware admission/closure and BusyBox effects are pending. [Prepared graph/CSV](../../docs/history/wk-runs/wk-20261012T212637Z-native-preparation.md). Queued next: thirteen-import CR4 image `191122ef5d68`, pin `4de928bd5`, after this wave's audit; [handoff/CSV](../../docs/history/wk-runs/wk-native-cr4-handoff-20261012.md). Active-wave retention shares published terminal subsets; future emitted/restored inputs link directly to P9. Unused raw retires after pushed analysis/CSV.
