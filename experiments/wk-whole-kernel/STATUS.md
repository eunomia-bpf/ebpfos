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
Pushed rules `80a48b18fe66`; verifier image `9534c876d19e`; [scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T205524393348Z.md). Fixed selected-hub compiled/own-body/closure delta +0/+0/+0 (same image/BTF and hub population); 0 diagnostic changes. Measured hubs: _copy_from_user, copy_from_kernel_nofault, __ebpfos_bound_apic_call_read, __ebpfos_bound_apic_call_write, __mod_zone_page_state, _prb_read_valid; other rows retain their previous measurements. Full batch continues; four CPUs/4 GiB, unchanged limits.
<!-- END WK HUB BOARD -->

Last completed run: compiled **18287/20,965**; own-body admitted **3179/20,965**; closure-complete **2873/20,965**. All-eBPF boot/BusyBox untested. Compiler/image-context delta versus `wk-20261012T082200Z`: compiled +355 (356 gained/1 lost); own-body admitted +3 (29 gained/26 lost); closure-complete +7 (7 gained/0 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution. [Named delta/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-completed-name-delta.md): admission losses retain 24 rejected / 2 not checked; compilation gains retain 15 admitted / 30 rejected / 311 not checked. BusyBox paths: **53/1,012 (5.24%) admitted with closure**; 80% target 810, gap 757. Largest path blockers (overlapping): `vma_interval_tree_augment_rotate` 847; `__const_udelay` 846; `_find_next_bit` 846. Recorded native imports satisfy dependencies; replacement/boot execution remains untested. [Coverage/CSV](../../docs/history/wk-runs/wk-busybox-coverage-20261012.md). Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `5685a9928bbe` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed. Audit passes: 18,804 unique complete loads, 13 exact cached / 18,791 fresh; nine initial partial records completed by individual retries. It verifies named failures, cause/blocker ranks and six closure rounds; 284 failed loads retain named global successes. Pre-report clock 16,291.0s; no isolated-rule timing claim.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13183 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2206 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 359 | V |
| loop_bound: infinite loop detected at insn # | 190 | U |
| verifier_limit: The sequence of # jumps is too complex. | 179 | U |
| pointer_provenance: # invalid mem access 'scalar' | 129 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 126 | V |
| offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 110 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 103 | V |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 86 | P |
| inline assembly: opcode=STI; effect instruction requires its lowering: STI | 42 | P |
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `__ebpfos_bound_apic_call_read` 13234 (unavailable body or binding, SC); `__const_udelay` 13230 (not compiled, SC); `__ebpfos_bound_apic_call_write` 13215 (unavailable body or binding, SC); `ktime_get_with_offset` 13206 (not compiled, SC); `fwnode_property_read_int_array` 13205 (not compiled, SC).

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause/idiom/callee rankings and named gradient flags: `results/wk-history/wk-20261012T115821Z.tar.gz`; actual compiler/KVM payloads remain in compressed P9 records. After pushed analysis/CSV, unused raw retires; consumed compressed cache/replay inputs and comparison tables remain.

Declared native set: **169 functions**, hardware/FPU ownership boundaries first; [plan/Entries](../../docs/native-set.md). [P’s source alias/fallback correction](../p-asm-files/native-memory-selection-20261012.md) consolidates five entries under the public memory dispatchers. SC has registered eleven imports; matching-image whole-run admission effect remains pending; this wave predates native lowering.


Active sole wave `wk-20261012T163930Z`: SC image `9534c876d19e`, pin `7939ca97a`, matching libbpf; configuration, four CPUs/4096 MiB and limits unchanged. Joined compilation emits 18,309/20,965 originals (+22); KVM verification continues, admission/closure pending. [Phase/CSV](../../docs/history/wk-runs/wk-20261012T163930Z-kvm-phase.md). [Handoff/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-fixed-memory-handoff.md). P9 remains enabled; unused published raw and intermediates retire. One WK image tree remains; disk measured 80.41%. Queued next guest `fb4facfe88af` uses SC’s pushed eleven native imports with frozen list, matching libbpf and expected image/BTF checks after this wave’s audit; [handoff/CSV](../../docs/history/wk-runs/wk-native-clock-handoff-20261012.md). [Verified 6.33 GB cache sharing/CSV](../../docs/history/wk-runs/wk-20261012T163930Z-terminal-input-links.md).
