# Whole-image batch

Last completed run: compiled **13885/20,965**; own-body admitted **2856/20,965**; closure-complete **2650/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +10 (10 gained/0 lost); own-body admitted +16 (17 gained/1 lost); closure-complete +11 (12 gained/1 lost). No per-rule attribution. `init_scattered_cpuid_features` loses admission/closure: its own body rejects pointer bitwise OR. All ten new compilations remain unadmitted. [Named delta/CSV](../../docs/history/wk-runs/wk-20261010T073245Z-delta.md).

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Initial compile-cache population: 10474.7s before reporting/audit; 9912 reused stock loads, 4125 new KVM loads. Cached raw logs undergo the same named-body/closure audit. Single-pass whole-image replay of the prior `loop-counts.so`: 40.71 minutes including reporting/audit; compiled/admitted/closure deltas +0/+6/+0; 13397 reused stock loads, 631 new KVM loads. Raw timing: `results/wk-cache/single-pass-timing.json.gz`.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9338 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 219 | U |
| loop_bound: infinite loop detected at insn # | 185 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 176 | V |
| verifier stopped at memory store without diagnostic | 147 | U |
| dependency binding unresolved | 134 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 115 | V |
| codegen: unimplemented opcode | 106 | U |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 93 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 91 | V |
| inline assembly: opcode=STAC; instruction or operand lowering required | 89 | P |
| codegen: unsupported argument ABI | 83 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 70 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 67 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 64 | V |
| inline assembly: opcode=OR8mi; instruction or operand lowering required | 61 | P |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8937 (not compiled, P); `__ebpfos_bound_apic_call_read` 8922 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8922 (not compiled, U); `_prb_read_valid` 8919 (not compiled, U); `__mod_zone_page_state` 8918 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T073245Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores). Post-cache one-plugin replay running in `results/wk-20261010T103220Z/`; new timing pending. Future completed-run handoffs also refresh the cache module ([27-test host control/CSV](../../docs/history/wk-runs/wk-20261010T103220Z-cache-reload.md)); active timing is unchanged. Stock retained: U's typed-store rule has not landed; frozen-compiler stock/L1 comparison is ready when it does. [Full analysis/CSV](../../docs/history/wk-runs/wk-20261010T073245Z.md).
