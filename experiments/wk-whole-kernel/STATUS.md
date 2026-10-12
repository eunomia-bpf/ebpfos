# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | no | not compiled | assembly: opcode=CALL64pcrel32; exception recovery required at offset 0: type/data 3, fixup section .text offset 5 | P |
| `copy_from_kernel_nofault` | yes | not checked | libbpf: failed to find BTF for extern 'init_top_pgt' [304] section: -2 | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | not compiled | binding unavailable: unassociated_update_sites, unattributed_memory_writes | SC |
| `__ebpfos_bound_apic_call_write` | no | not compiled | binding unavailable: unassociated_update_sites, unattributed_memory_writes | SC |
| `__mod_zone_page_state` | no | not compiled | assembly: typed CPU/context storage binding required | U |
| `_prb_read_valid` | yes | rejected | pointer_provenance: # pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | U |
Pushed rules `1aec86dd020b`; [scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T013957967367Z.md). Fixed six-hub compiled/own-body/closure delta +0/+0/+0; 2 diagnostic changes. Full batch continues; four CPUs/4 GiB, unchanged limits. [Exact load-stop readback/CSV](../../docs/history/wk-runs/wk-20261011T235356Z-hub-load-stop-readback.md).
<!-- END WK HUB BOARD -->

Last completed run: compiled **17643/20,965**; own-body admitted **3002/20,965**; closure-complete **2776/20,965**. All-eBPF boot/BusyBox untested. Active `235356` compilation completed: **17,650/20,965 originals**, **484 auxiliaries**, original delta **+7/−0** across compiler/guest context ([CSV](../../docs/history/wk-runs/wk-20261011T235356Z-compiler-context-delta.csv)); KVM active on U’s refreshed L1 image `1d1d9af62b94`: **17,869 load candidates**, **8 exact verdict reuses**, **17,861 new candidates** ([load-start CSV](../../docs/history/wk-runs/wk-20261011T235356Z-load-start.csv)); final named verdicts/closure pending.

Delta from previous full run on the same IR/BTF/guest image: compiled +5 (5 gained/0 lost); own-body admitted -10 (6 gained/16 lost); closure-complete -8 (5 gained/13 lost). No per-rule attribution.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2cb639d4f871` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed rerun: 9965.4s before reporting/audit; 13 reused stock loads, 17810 new KVM loads. Cached raw logs undergo the same named-body/closure audit.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 12704 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2189 | SC |
| inline assembly: typed CPU/context storage binding required | 360 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 340 | V |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 306 | P |
| verifier_limit: The sequence of # jumps is too complex. | 222 | U |
| loop_bound: infinite loop detected at insn # | 199 | U |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 150 | P |
| pointer_provenance: # invalid mem access 'scalar' | 128 | V |
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 12658 (not compiled, P); `__ebpfos_bound_apic_call_read` 12631 (unavailable body or binding, SC); `__ebpfos_bound_apic_call_write` 12630 (unavailable body or binding, SC); `bpf_local_irq_restore` 12628 (not compiled, P); `bpf_local_irq_save` 12628 (not compiled, P).

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T210138Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/wk-typed-store-3fde97bea/image` (all cores).
