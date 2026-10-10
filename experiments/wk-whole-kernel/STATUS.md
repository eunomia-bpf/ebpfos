# Whole-image batch

Completed: compiled **13851/20,965**; own-body admitted **2813/20,965**; closure-complete **2605/20,965**. All-eBPF boot/BusyBox untested.

Previous full-run delta (same IR/BTF/guest): compiled -42 (17 gained/59 lost); own-body admitted -16 (37 gained/53 lost); closure-complete +3 (23 gained/20 lost). Per-rule attribution unavailable.

LLVM 18.1.3/canonical IR/BTF; stock Linux `2d3e88d9f` KVM, unchanged limits. Named-global own-body success counts despite later callee load rejection. Real callees stay global; compiler-kept static helpers use caller context. Missing bodies/bindings and pre-body stops are unmeasured; no placeholders or entry execution.

Initial cache population: 11315.8s before reporting/audit; 10208 reused stock loads/3796 new KVM loads. Cached logs: identical named-body/closure audit. Single-pass trial `033216` interrupted after 728.4s at 21,321/21,322 compile rows by a zero-byte generated cache output; repaired `putname` completes compilation, but admission timing remains unmeasured. Cache output recovery and executable modes repaired; newer compiler batch `035509` active.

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

Callee/binding ranks by blocked compiled functions (overlap): `sized_strscpy` 8910 (not compiled, P); `__ebpfos_bound_apic_call_read` 8895 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8895 (not compiled, U); `_prb_read_valid` 8892 (not compiled, U); `__mod_zone_page_state` 8891 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

Owners: U effects/opcodes; V types; P inline assembly (effects with U); SC bindings/CALLX. Closure-complete conjoins source/auxiliary admissions over the recorded graph; open edges block it. `results/wk-20261010T001808Z/summary.json.gz` retains full cause/diagnostic/idiom/callee ranks; adjacent per-function/verdict tables and compressed KVM logs. Completed compiler logs/rows/link records: ZIPs of original gzip members; objects/units discarded. Two completed raw runs retained; historical comparisons kept. Cache repair evidence: `results/wk-cache-faults-20261010/`.

[Full report/rounds](../../docs/history/2026-10-10-wk-whole-kernel-rounds.md#completed-001808-report-before-condensation). [Cleanup audit](../../results/docs-cleanup-wk-completed-001808-report-20261010.tar.gz); [CSV](cleanup-wk-completed-001808-report.csv).
