# Whole-image batch

Last completed run: compiled **14227/20,965**; own-body admitted **2947/20,965**; closure-complete **2728/20,965**. All-eBPF boot/BusyBox untested.

Stock/L1 comparison (compiled/own-body admitted/closure-complete): **13964/2922/2711 → 14227/2947/2728**, delta +263/+25/+17. Frozen compiler; fresh image-matched bindings/bodies; limits unchanged. This is an image/BTF delta, including other L1 changes, not isolated rule attribution. [Both-arm analysis/CSV](../../docs/history/wk-runs/wk-20261010T201109Z.md); all named verdicts: `kernel-comparison-functions.jsonl.gz` alongside the raw logs.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2c01257669ea` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Initial compile-cache population: 7623.8s before reporting/audit; 0 reused stock loads, 14389 new KVM loads. Cached raw logs undergo the same named-body/closure audit.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9643 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3715 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 298 | V |
| inline assembly: opcode=TRAP; memory instruction requires its lowering: TRAP | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 221 | U |
| loop_bound: infinite loop detected at insn # | 192 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 121 | V |
| pointer_provenance: # invalid mem access 'scalar' | 119 | V |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 93 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 92 | V |
| verifier stopped at memory store without diagnostic | 91 | U |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 89 | P |
| codegen: unsupported argument ABI | 77 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 68 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 66 | V |
| inline assembly: locked opcode=OR8mi; atomic memory update requires typed storage or instruction-result binding | 61 | U |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 60 | P |
| return_abi: At subprogram exit the register # is not a scalar value (map_value) | 60 | V |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 9373 (not compiled, P); `copy_from_kernel_nofault` 9346 (not compiled, U); `__ebpfos_bound_apic_call_read` 9345 (unavailable body or binding, SC); `do_swap` 9345 (not compiled, SC); `__ebpfos_bound_apic_call_write` 9344 (unavailable body or binding, SC). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T201109Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/wk-typed-store-094d11884/image` (all cores).
