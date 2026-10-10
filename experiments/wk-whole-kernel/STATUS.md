# Whole-image batch

Last completed run: compiled **13851/20,965**; own-body admitted **2813/20,965**; closure-complete **2605/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled -42 (17 gained/59 lost); own-body admitted -16 (37 gained/53 lost); closure-complete +3 (23 gained/20 lost). No per-rule attribution.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Initial compile-cache population: 11315.8s before reporting/audit; 10208 reused stock loads, 3796 new KVM loads. Cached raw logs undergo the same named-body/closure audit.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9309 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 214 | U |
| loop_bound: infinite loop detected at insn # | 185 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 171 | V |
| verifier stopped at memory store without diagnostic | 146 | U |
| dependency binding unresolved | 134 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 119 | V |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 110 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 108 | V |
| codegen: unimplemented opcode | 106 | U |
| codegen: unsupported argument ABI | 90 | V |
| inline assembly: opcode=STAC; instruction or operand lowering required | 89 | P |
| inline assembly: opcode=OR8mi; instruction or operand lowering required | 82 | P |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 69 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 64 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 63 | V |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8910 (not compiled, P); `__ebpfos_bound_apic_call_read` 8895 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8895 (not compiled, U); `_prb_read_valid` 8892 (not compiled, U); `__mod_zone_page_state` 8891 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T001808Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores). Single-pass loop-rule timing queued after initial cache population.
