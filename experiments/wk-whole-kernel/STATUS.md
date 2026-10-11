# Whole-image batch

Last completed run: compiled **17248/20,965**; own-body admitted **2975/20,965**; closure-complete **2753/20,965**. All-eBPF boot/BusyBox untested.

Compiler/image-context delta versus `wk-20261011T081925Z`: compiled +31 (31 gained/0 lost); own-body admitted +18 (18 gained/0 lost); closure-complete +18 (18 gained/0 lost). [Named gains/CSV](../../docs/history/wk-runs/wk-20261011T115921Z-completed-name-delta.md): the 18 own/closure gains match and include all four registration losses; none is a new emission. Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `5249affa16bb` KVM, limits unchanged. Known unsafe qualified-global admissions on this image; [controls/CSV](../../docs/history/wk-runs/wk-20261011T115921Z-contract-boundary-readback.md). Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Context population: 169.93 minutes before report/audit; **176.25 minutes** through first publication/retention, before cache pruning. 17321 fresh KVM loads/263 archives audited; 0 reused. 128 panic-interrupted loads recovered individually; limits unchanged. [P9 query control/CSV](../../docs/history/wk-runs/wk-20261011T145603Z-leaf-symbol-context.md) and [direct preparation control/CSV](../../docs/history/wk-runs/wk-20261011T145603Z-direct-preparation-context.md): unchanged consumed inputs survive guest changes; load-verdict keys unchanged. 219 host controls pass; next-boundary adoption, no whole-run speedup claimed. Store diagnostics: 110→82 unwritable destinations/26 missing field authority/2 misaligned accesses; counts unchanged ([readback/CSV](../../docs/history/wk-runs/wk-20261011T115921Z-store-alignment-diagnostics.md)).

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 12331 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2189 | SC |
| inline assembly: typed CPU/context storage binding required | 735 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 308 | V |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 305 | P |
| verifier_limit: The sequence of # jumps is too complex. | 220 | U |
| loop_bound: infinite loop detected at insn # | 191 | U |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 150 | P |
| pointer_provenance: # invalid mem access 'scalar' | 125 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 115 | V |
| inline assembly: opcode=RDMSR; exception recovery required at offset 0: type/data 9, fixup section .text offset 2 | 97 | P |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 92 | V |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 86 | P |
| other: pointer store: destination is not writable | 82 | V |
| types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 76 | V |
| inline assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI | 70 | V |
| verifier_limit: BPF program is too large. Processed # insn | 69 | U |
| inline assembly: opcode=WRMSR; exception recovery required at offset 0: type/data 8, fixup section .text offset 2 | 61 | P |
| return_abi: At subprogram exit the register # is not a scalar value (map_value) | 60 | V |
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 12235 (not compiled, P); `copy_from_kernel_nofault` 12210 (not compiled, V); `__ebpfos_bound_apic_call_read` 12208 (unavailable body or binding, SC); `__ebpfos_bound_apic_call_write` 12207 (unavailable body or binding, SC); `__mod_zone_page_state` 12204 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T115921Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

[Active compile/preparation/CSV](../../docs/history/wk-runs/wk-20261011T145603Z-preparation-checkpoint.md): **17625/20,965 originals** (+377/0 losses versus C6), **440/516 auxiliaries**. **17377 originals + 440 auxiliaries load-ready** (+446 originals/0 losses: 377 new emissions, 69 already compiled). **248 preparation failures: 245 CPU/context, 3 argument ABI**. Clock: 36.48 minutes compile; **144.47** through preparation/verdict lookups, before KVM; complete rerun latency pending. 12,517 compiled source roots reach uncompiled bodies; [compiler causes/blockers/CSV](../../docs/history/wk-runs/wk-20261011T145603Z-compiler-delta.md) retain CPU/context 497→117 and three advanced failures. Source graphs still block 374 new emissions; three are complete. **16,826** common ELFs match; changed image/BTF/field authority require fresh loads, **0 reused**.

Sole watcher PID 4042110 now verifies real-callee loads for `wk-20261011T145603Z` on repaired L1 `5c4c21634`, image `750abad6919b`, fresh matching descriptors (16 jobs, batch 128, 6 load workers); full verdicts pending. [Completed analysis/CSV](../../docs/history/wk-runs/wk-20261011T115921Z.md); [live handoff/CSV](../../docs/history/wk-runs/wk-20261011T145603Z.md). Next audited-boundary image: [published `3fde97bea` build/CSV](../../docs/history/wk-runs/wk-typed-store-image-3fde97bea.md), image `2cb639d4f871`, configuration delta zero; WK verdicts pending. Active frozen libbpf lacks field-authority transport ([readback/CSV](../../docs/history/wk-runs/wk-20261011T145603Z-loader-library-readback.md)). [Next handoff readback/CSV](../../docs/history/wk-runs/wk-20261011T145603Z-watch-readback.md). [Disk retention/CSV](../../docs/history/wk-runs/wk-20261011T145603Z-abandoned-setups-retention.md). [Store diagnostics/CSV](../../docs/history/wk-runs/wk-20261011T145603Z-pointer-store-diagnostics.md).
