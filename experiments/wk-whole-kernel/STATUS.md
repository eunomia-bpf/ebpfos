# Whole-image batch

Last completed run: compiled **14198/20,965**; own-body admitted **2958/20,965**; closure-complete **2737/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +0 (0 gained/0 lost); own-body admitted +0 (0 gained/0 lost); closure-complete +0 (0 gained/0 lost). No per-rule attribution.

Paired stock→L1: +263 compiled/+25 admitted/+17 closure (34 admissions gained/9 lost; other L1 changes included), already published with both verdict arms. Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2c01257669ea` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed caches key exact unit/pass inputs and complete loaded ELF/callee payloads, image/BTF and loader. Last full run: 21,330 terminal compile results and 14,354 loads reused, 0 new KVM. Its 5,689.6s clock spans interrupted publication; recovery is separate ([analysis/CSV](../../docs/history/wk-runs/wk-20261011T002309Z-delta.md)). Prior completed single-plugin replay: **25.34min; minutes target unmet**. The current run uses split optimizer stages, stable assembly paths and lazy scratch. The queued replay adopts reader caches, deferred stages, bounded decoded-blob reuse and streaming publication, then measures the full changed-plugin clock; host controls are not that measurement.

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
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 9342 (not compiled, P); `copy_from_kernel_nofault` 9315 (not compiled, U); `__ebpfos_bound_apic_call_read` 9314 (unavailable body or binding, SC); `__ebpfos_bound_apic_call_write` 9313 (unavailable body or binding, SC); `_prb_read_valid` 9312 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T002309Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Active [compiler checkpoint/CSV](../../docs/history/wk-runs/wk-20261011T020934Z-compiler-checkpoint.md): **15,578 originals**, +1380 (1381 gained/1 lost: `bad_inode_rename2`, six-argument ABI); 262 auxiliaries. [Early KVM checkpoint](../../docs/history/wk-runs/wk-early-ready-20261011T0326.md): 32 selected loads in 8.94s; 10 admitted/2 rejected/20 unchecked, no new named admissions. V’s [nullable-chain diagnosis](../v-verifier/X86-EVENT-REGRESSION-20261011.md) keeps `is_x86_event`’s regression open; `in_gate_area` remains unchecked at map ownership, repeated in individual guests. [Preparation/cost CSV](../../docs/history/wk-runs/wk-20261011T020934Z-preparation-checkpoint.md): 32 verdicts reused/15,616 fresh loads scheduled; 12,711 unchanged objects need the new store-check context. Full loads/closure and incremental timing pending. V’s [ABI repair](../v-verifier/UNUSED-OBJECT-ABI-20261011.md) awaits the next source snapshot. [Streaming control](../../docs/history/wk-runs/wk-streamed-rows-20261011T0344.md): all 20,965 prior rows byte-identical, 23.4 MiB peak RSS; 154 host tests, no new KVM or whole-run timing. [Queued descriptor image/readback/CSV](../../docs/history/wk-runs/wk-typed-store-image-10cd39cd2.md): pin `10cd39cd2`, image `e60a97ff35c0`, built in 6.58min; configuration/limits unchanged, 12 expected descriptors, private store fixture excluded. Register-store image `9aa2fda47` is building from committed source. Refresh follows baseline/single-plugin timing; no new-image verdict.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/wk-typed-store-094d11884/image` (all cores).
