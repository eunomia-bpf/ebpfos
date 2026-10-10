# Whole-image batch

Last completed run: compiled **13964/20,965**; own-body admitted **2922/20,965**; closure-complete **2711/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +0 (0 gained/0 lost); own-body admitted +12 (12 gained/0 lost); closure-complete +12 (12 gained/0 lost). No per-rule attribution.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed rerun: 6227.9s before reporting/audit; 14000 reused stock loads, 117 new KVM loads. Cached raw logs undergo the same named-body/closure audit. Single-pass whole-image replay of the prior `loop-counts.so`: 25.34 minutes including reporting/audit; compiled/admitted/closure deltas +0/+5/-1; 13696 reused stock loads, 379 new KVM loads. Raw timing: `results/wk-cache/single-pass-timing.json.gz`.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9490 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; memory instruction requires its lowering: TRAP | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 221 | U |
| loop_bound: infinite loop detected at insn # | 191 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 181 | V |
| verifier stopped at memory store without diagnostic | 148 | U |
| pointer_provenance: # invalid mem access 'scalar' | 120 | V |
| codegen: unimplemented opcode | 109 | U |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 94 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 90 | V |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 89 | P |
| codegen: unsupported argument ABI | 75 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 70 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 68 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 63 | V |
| inline assembly: locked opcode=OR8mi; atomic memory update requires typed storage or instruction-result binding | 61 | U |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 60 | P |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 9174 (not compiled, P); `sized_strscpy` 9162 (not compiled, P); `copy_from_kernel_nofault` 9147 (not compiled, U); `__ebpfos_bound_apic_call_read` 9146 (unavailable body or binding, SC); `do_swap` 9146 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T181917Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).
