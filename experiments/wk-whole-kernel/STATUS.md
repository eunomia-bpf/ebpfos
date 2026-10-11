# Whole-image batch

Production baseline: compiled **17217/20,965**; own-body admitted **2957/20,965**; closure-complete **2735/20,965**. Frozen prior-plugin replay: **17217 / 2962 / 2734**, six own-body gains/one loss; closure loses `tk_xtime_add`. [Replay readback/CSV](../../docs/history/wk-runs/wk-20261011T111520Z-readback.md). All-eBPF boot/BusyBox untested. Current compiler-only checkpoint: **17248/20,965 originals**, **399/474 auxiliaries**, **+31 originals** (31 gained/0 lost); KVM running; guest memory retries and closure pending. [Checkpoint/CSV](../../docs/history/wk-runs/wk-20261011T115921Z-compiler-readback.md). [Guest failure/CSV](../../docs/history/wk-runs/wk-20261011T115921Z-guest-memory-95.md).

Delta versus `052645Z`: **+1188 compiled / +9 own-body / +6 closure**; gains/losses 1188/0, 13/4, 10/4. IR/source BTF match; descriptor/image and seven compiler artifacts changed, so no single-rule credit. [Named delta/CSV](../../docs/history/wk-runs/wk-20261011T081925Z-full-delta.md). Four lost bodies stop before checking at unregistered `locked_or8` (U). [U's focused KVM recovery/CSVs](../u-imports/registration-losses-20261011.md) admits all four on its current image; whole-image recovery remains pending.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `29ff660fa443` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed rerun: cold descriptor-context clock **175.22 minutes** through initial report/audit/publication and payload retention, before cache pruning; 17,245 fresh KVM loads, zero reused verdicts. Original before-report phase: 10117.350s. Units/reached compiler prefixes and complete loaded-object/verifier-context keys reuse unchanged results. Prior completed replay **34.37 minutes**. Saved cached logs receive the same named-body/closure audit. Single-pass whole-image replay of the prior `loop-counts.so`: 31.40 minutes including reporting/audit; compiled/admitted/closure deltas +0/+5/-1; 16659 reused stock loads, 586 new KVM loads. Raw timing: `results/wk-cache/single-pass-timing.json.gz`. Cause table: completed `081925Z`.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 12299 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2186 | SC |
| inline assembly: typed CPU/context storage binding required | 735 | U |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 306 | P |
| pointer_provenance: # invalid mem access 'mem_or_null' | 303 | V |
| verifier_limit: The sequence of # jumps is too complex. | 221 | U |
| loop_bound: infinite loop detected at insn # | 192 | U |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 149 | P |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 121 | V |
| pointer_provenance: # invalid mem access 'scalar' | 119 | V |
| verifier stopped at memory store without diagnostic | 99 | U |
| inline assembly: opcode=RDMSR; exception recovery required at offset 0: type/data 9, fixup section .text offset 2 | 97 | P |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 94 | V |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 86 | P |
| types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 75 | V |
| inline assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI | 69 | V |
| verifier_limit: BPF program is too large. Processed # insn | 69 | U |
| codegen: unsupported argument ABI | 62 | V |
| inline assembly: opcode=WRMSR; exception recovery required at offset 0: type/data 8, fixup section .text offset 2 | 61 | P |
| koperation_registration: kfunc btf_id # is not registered as a KOperation | 19 | U |
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 12158 (not compiled, P); `copy_from_kernel_nofault` 12133 (not compiled, V); `__ebpfos_bound_apic_call_read` 12131 (unavailable body or binding, SC); `__ebpfos_bound_apic_call_write` 12130 (unavailable body or binding, SC); `__mod_zone_page_state` 12127 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T081925Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/wk-typed-store-c6e040983/image` (16 compiler/KVM workers, 6 load workers). The sole watcher runs matching compilation `115921Z` on pushed `c6e040983`, after [assembly-input/watch-key repair](../../docs/history/wk-runs/wk-20261011T114649Z-source-input-recovery.md); configuration/limits unchanged. C6 has [unsafe qualified-global admissions](../../docs/history/wk-runs/wk-20261011T115921Z-contract-boundary-readback.md). [U's queued `5c4c21634` image/CSV](../../docs/history/wk-runs/wk-typed-store-image-5c4c21634.md), SHA `750abad6919b`, awaits this completed/audited boundary and fresh matching descriptor compilation; KVM verdict pending. [Controller readback/CSV](../../docs/history/wk-runs/wk-20261011T115921Z-queued-image-5c4c21634-readback.md). The replay's minutes target remains unmet. [First stock/L1 paired verdicts](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md) remain published. Saved-log reparsing corrected 19 diagnostics without count changes; 203 WK/3 preparer host tests and the full KVM-log audit pass. [Input-transition report/CSV](../../docs/history/wk-runs/wk-20261011T115921Z-input-transition-report.md) automates separately labeled prior-production deltas across image changes; current verdicts pending.
