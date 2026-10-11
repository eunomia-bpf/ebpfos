# Whole-image batch

Last completed run: compiled **15578/20,965**; own-body admitted **2545/20,965**; closure-complete **2398/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +1380 (1381 gained/1 lost); own-body admitted -413 (1 gained/414 lost); closure-complete -339 (1 gained/340 lost). No per-rule attribution. [Named loss partition/CSV](../../docs/history/wk-runs/wk-20261011T020934Z-admission-losses.md): 393 map-ownership stops, 18 body rejections, one uncompiled, two other unchecked; sole gain `has_managed_zone`.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2c01257669ea` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed rerun: **162.39min complete** (154.71min before report/audit; changed loader/authority), 32 reused stock loads and 15,616 fresh loads. [Analysis/CSV](../../docs/history/wk-runs/wk-20261011T020934Z.md). Prior completed single-plugin replay: **25.34min; minutes target unmet**. Frozen replay `045218Z` is preparing loads; its full clock remains pending ([partial analysis/CSV](../../docs/history/wk-runs/wk-20261011T045218Z.md)). Cached logs receive the same named-body/closure audit.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 10872 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 2198 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2180 | SC |
| map_ownership: map is exclusively owned by another BPF program | 699 | U |
| inline assembly: opcode=TRAP; memory instruction requires its lowering: TRAP | 269 | P |
| pointer_provenance: # invalid mem access 'mem_or_null' | 257 | V |
| verifier_limit: The sequence of # jumps is too complex. | 196 | U |
| loop_bound: infinite loop detected at insn # | 154 | U |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 141 | P |
| linked_assembly-requirements: error: unlowered x86 assembly: segmented opcode=MOV64rm; typed CPU/context storage binding | 115 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 90 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 87 | V |
| codegen: unsupported argument ABI | 83 | V |
| verifier stopped at memory store without diagnostic | 79 | U |
| inline assembly: locked opcode=OR8mi; atomic memory update requires typed storage or instruction-result binding | 77 | U |
| pointer_provenance: # invalid mem access 'scalar' | 76 | V |
| inline assembly: opcode=RDMSR; exception recovery required at offset 0: type/data 9, fixup section .text offset 2 | 69 | P |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 68 | V |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 63 | P |
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 10629 (not compiled, P); `copy_from_kernel_nofault` 10604 (not compiled, V); `__ebpfos_bound_apic_call_read` 10601 (unavailable body or binding, SC); `__ebpfos_bound_apic_call_write` 10600 (unavailable body or binding, SC); `_prb_read_valid` 10599 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T020934Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/wk-typed-store-094d11884/image` (all cores). After single-plugin timing publication, the sole controller switches to [verified register-store image `9aa2fda47`](../../docs/history/wk-runs/wk-typed-store-image-9aa2fda47.md), with unchanged configuration/limits; no new-image verdict yet. The next source build also adopts [U’s internal-map loader repair](../u-imports/map-ownership-20261011.md): three exact focused recoveries; whole-image delta pending. The [paired stock/L1 result](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md) remains separate.
