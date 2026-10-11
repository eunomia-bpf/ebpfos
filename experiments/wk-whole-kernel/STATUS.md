# Whole-image batch

Last completed run: compiled **14198/20,965**; own-body admitted **2958/20,965**; closure-complete **2737/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled -29 (0 gained/29 lost); own-body admitted +11 (11 gained/0 lost); closure-complete +9 (9 gained/0 lost). No per-rule attribution.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2c01257669ea` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed rerun: 5729.7s before reporting/audit; 14111 reused stock loads, 243 new KVM loads. Cached raw logs undergo the same named-body/closure audit.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9607 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3705 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2204 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 298 | V |
| inline assembly: opcode=TRAP; memory instruction requires its lowering: TRAP | 255 | P |
| verifier_limit: The sequence of # jumps is too complex. | 222 | U |
| loop_bound: infinite loop detected at insn # | 193 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 121 | V |
| pointer_provenance: # invalid mem access 'scalar' | 119 | V |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 98 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 93 | V |
| verifier stopped at memory store without diagnostic | 91 | U |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 89 | P |
| codegen: unsupported argument ABI | 77 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 68 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 66 | V |
| inline assembly: locked opcode=OR8mi; atomic memory update requires typed storage or instruction-result binding | 61 | U |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 60 | P |
| return_abi: At subprogram exit the register # is not a scalar value (map_value) | 60 | V |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 9342 (not compiled, P); `copy_from_kernel_nofault` 9315 (not compiled, U); `__ebpfos_bound_apic_call_read` 9314 (unavailable body or binding, SC); `__ebpfos_bound_apic_call_write` 9313 (unavailable body or binding, SC); `_prb_read_valid` 9312 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T222602Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/wk-typed-store-094d11884/image` (all cores).
