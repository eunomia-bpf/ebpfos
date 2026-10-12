# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | yes | not checked | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | P |
| `copy_from_kernel_nofault` | yes | not checked | btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | not compiled | binding unavailable: unassociated_update_sites, unattributed_memory_writes | SC |
| `__ebpfos_bound_apic_call_write` | no | not compiled | binding unavailable: unassociated_update_sites, unattributed_memory_writes | SC |
| `__mod_zone_page_state` | yes | rejected | pointer_provenance: # invalid mem access 'mem_or_null' | U |
| `_prb_read_valid` | yes | rejected | pointer_provenance: # pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | U |
Pushed rules `05c43f284f41`; [scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T075615775931Z.md). Fixed selected-hub compiled/own-body/closure delta +0/+0/+0; 0 diagnostic changes. Measured hubs: _copy_from_user, copy_from_kernel_nofault, __ebpfos_bound_apic_call_read, __ebpfos_bound_apic_call_write, __mod_zone_page_state, _prb_read_valid; other rows retain their previous measurements. Full batch continues; four CPUs/4 GiB, unchanged limits.
<!-- END WK HUB BOARD -->

Last completed run: compiled **17650/20,965**; own-body admitted **3015/20,965**; closure-complete **2782/20,965**. All-eBPF boot/BusyBox untested. Active `032234` uses refreshed fixture-free descriptors `2038aa1b6991` ([refresh CSV](../../docs/history/wk-runs/wk-20261012T030425Z-guest-refresh.csv)); compilation complete: **17831/20,965** originals, **+181** versus `235356` (195 gains/14 losses; none previously admitted or closed); [named delta/CSV](../../docs/history/wk-runs/wk-20261012T032234Z-compiler-context-readback.md). KVM active: 18,331 load candidates, 12 exact verdict reuses, 18,319 new candidates ([load-start CSV](../../docs/history/wk-runs/wk-20261012T032234Z-load-start.csv)); admission/closure pending; new `__const_udelay` indirect-target refusal (SC) blocks 12,427 compiled roots in the source graph.

Compiler/image-context delta versus `wk-20261011T210138Z`: compiled +7 (7 gained/0 lost); own-body admitted +13 (13 gained/0 lost); closure-complete +6 (6 gained/0 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution. [Named gains/CSV](../../docs/history/wk-runs/wk-20261011T235356Z-named-context-delta.md).

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `1d1d9af62b94` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed rerun: 10973.1s before reporting/audit; 8 reused stock loads, 17861 new KVM loads. Cached raw logs undergo the same named-body/closure audit.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 12704 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2189 | SC |
| inline assembly: typed CPU/context storage binding required | 356 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 332 | V |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 306 | P |
| verifier_limit: The sequence of # jumps is too complex. | 222 | U |
| loop_bound: infinite loop detected at insn # | 196 | U |
| pointer_provenance: # invalid mem access 'scalar' | 128 | V |
| inline assembly: opcode=CALL64pcrel32; exception recovery required at offset 0: type/data 3, fixup section .text offset 5 | 126 | P |
| codegen: unimplemented opcode | 0 | U |

Completed full-run callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 12658 (not compiled, P); `__ebpfos_bound_apic_call_read` 12631 (unavailable body or binding, SC); `__ebpfos_bound_apic_call_write` 12630 (unavailable body or binding, SC); `bpf_local_irq_restore` 12628 (not compiled, P); `bpf_local_irq_save` 12628 (not compiled, P). Later [scoped copy gain/CSV](../../docs/history/wk-runs/wk-hubs-20261012T034214844337Z.md) adds one compiled hub (+1/+0/+0); full remeasurement is pending.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T235356Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Active command: `python3 .build/wk-resume032234-cache4.py`: 13,743 complete serial records + 12 exact cache reuses; 4,576 uncached KVM candidates. Four concurrent guests, each four CPUs/4 GiB; verifier limits unchanged. Saved-load evidence processing is active; full audit pending. [Recovery/CSV](../../docs/history/wk-runs/wk-20261012T032234Z-controller-recovery.md); [overlap repair/CSV](../../docs/history/wk-runs/wk-20261012T032234Z-recovered-record-overlap.md).
