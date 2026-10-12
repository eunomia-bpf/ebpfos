# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | yes | rejected | pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | P |
| `copy_from_kernel_nofault` | yes | rejected | no_diagnostic | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | not compiled | binding unavailable: unassociated_update_sites, unattributed_memory_writes | SC |
| `__ebpfos_bound_apic_call_write` | no | not compiled | binding unavailable: unassociated_update_sites, unattributed_memory_writes | SC |
| `__mod_zone_page_state` | yes | rejected | pointer_provenance: # invalid mem access 'mem_or_null' | U |
| `_prb_read_valid` | yes | rejected | pointer_provenance: # pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | U |
Pushed rules `efd75a3d4602`; verifier image `5685a9928bbe`; [scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T135747151592Z.md). Fixed selected-hub compiled/own-body/closure delta +0/+0/+0 (same image/BTF and hub population); 0 diagnostic changes. Measured hubs: _copy_from_user, copy_from_kernel_nofault, __ebpfos_bound_apic_call_read, __ebpfos_bound_apic_call_write, __mod_zone_page_state, _prb_read_valid; other rows retain their previous measurements. Full batch continues; four CPUs/4 GiB, unchanged limits.
<!-- END WK HUB BOARD -->

Last completed run: compiled **17932/20,965**; own-body admitted **3176/20,965**; closure-complete **2866/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +101 (101 gained/0 lost); own-body admitted +0 (0 gained/0 lost); closure-complete +0 (0 gained/0 lost). Compile gains: 95 own bodies unchecked / six rejected, all unclosed; [named delta and causes/CSVs](../../docs/history/wk-runs/wk-20261012T082200Z-completed-name-delta.md). No per-rule attribution.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2038aa1b6991` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Audit passes: 18,437 unique complete loads, 16,228 exact cached / 2,209 fresh KVM; 303 failed loads retain named global successes. Pre-report clock 12,241.0s; no isolated-rule timing claim.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 12901 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2206 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 349 | V |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 305 | P |
| loop_bound: infinite loop detected at insn # | 196 | U |
| verifier_limit: The sequence of # jumps is too complex. | 183 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 143 | V |
| pointer_provenance: # invalid mem access 'scalar' | 130 | V |
| offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 111 | V |
| codegen: unimplemented opcode | 0 | U |

Last completed run’s blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `__ebpfos_bound_apic_call_read` 12896 (unavailable body or binding, SC); `__const_udelay` 12892 (not compiled, SC); `__ebpfos_bound_apic_call_write` 12877 (unavailable body or binding, SC); `fwnode_property_read_int_array` 12867 (not compiled, SC); `ktime_get_with_offset` 12867 (not compiled, SC).

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause/idiom/callee rankings and named gradient flags: `results/wk-history/wk-20261012T082200Z.tar.gz`; actual compiler/KVM payloads remain in compressed P9 records. After pushed analysis/CSV, unused raw retires; consumed compressed cache/replay inputs and comparison tables remain.

Next sole wave `wk-20261012T115821Z` runs on verified L1 image `5685a9928bbe` (pin `e538a77cc`), same configuration and limits; four host workers/six preparation workers, each guest four CPUs/4096 MiB. Compilation joined: **18,287/20,965 originals**, plus **520/612 auxiliaries**, emit; load preparation is running, own-body admission and closure pending. Current uncompiled-callee source reach blocks 13027 compiled originals; overlapping top blockers: `__ebpfos_bound_apic_call_read` 12856; `__const_udelay` 12852; `__ebpfos_bound_apic_call_write` 12837; `ktime_get_with_offset` 12828; `fwnode_property_read_int_array` 12827 ([checkpoint/CSV](../../docs/history/wk-runs/wk-20261012T115821Z.md)). Completed six-hub checks on this guest measure 4 compiled/0 admitted/0 closed, matched-context delta 0/0/0; the named `f198d1431068` check reuses all 13 verdicts. The earlier candidate +1 transition is kept separate ([matching-baseline controls/readback/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-hub-comparison-context.md)). Further pushed compiler checks are running; full verdicts remain pending. All 18,807 emitted units now reuse CAS: 37,614 equal decoded files, 6.72 GB net allocation reclaimed ([37 host controls and actual readback/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-terminal-input-links.md)). The checkpoint push/reclamation recovery is published; it reran no compiler or guest. SC image `9534c876d19e` (pin `7939ca97a`, matching source libbpf, unchanged configuration/budgets) is queued at the normal post-baseline boundary; [handoff readback/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-fixed-memory-handoff.md). Canonical assets stay in place; P9 caches remain enabled; one WK image build tree remains after [unused older-tree retirement/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-older-image-retirement.md) (2.01 GB removed). A separately published inactive hub build is also retired: [inventory/outcome/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-scoped-build-retirement.md), 0.52 GB removed. Two [superseded preparation builds/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-superseded-preparation-retirement.md) also retire: 0.34 GB removed; disk 85.38%.
