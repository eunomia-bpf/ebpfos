# Whole-image batch

Production baseline: compiled **15578/20,965**; own-body admitted **2545/20,965**; closure-complete **2398/20,965**. Boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +1380 (1381 gained/1 lost); own-body admitted -413 (1 gained/414 lost); closure-complete -339 (1 gained/340 lost). No per-rule attribution. [Named loss partition/CSV](../../docs/history/wk-runs/wk-20261011T020934Z-admission-losses.md): 393 map-ownership stops, 18 body rejections, one uncompiled, two other unchecked; sole gain `has_managed_zone`.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2c01257669ea` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed rerun: baseline **162.39min complete** (changed loader/authority), 32 reused / 15,616 fresh loads. Latest frozen `loop-counts.so` replay: **34.37min; minutes target unmet**, 15,112 reused / 536 fresh KVM loads; compiled/admitted/closure delta **0/+3/0**. Phases: compilation 13.17, preparation 6.75, verdicts 4.52, audit 2.18, other reporting/retention/setup 7.75min. [Analysis/CSV](../../docs/history/wk-runs/wk-20261011T045218Z.md). This is one changed plugin artifact, not a typical-rule distribution or isolated heuristic; cached raw logs receive the same audit. [Prefix-cache control/CSV](../../docs/history/wk-runs/wk-lowering-prefix-20261011T0601.md): 192 warm units 4.86–5.77→2.92–3.57s, identical outputs/logs; skips four upstream stages. [Output-packing control/CSV](../../docs/history/wk-runs/wk-compiler-output-pack-20261011.md): 320 outputs 0.93–0.94→0.24–0.25s, +3.3MiB storage. [Leaf-symbol control/CSV](../../docs/history/wk-runs/wk-leaf-symbol-cache-20261011.md): 128 queries 0.49–0.52→0.16–0.17s; identical ELFs. Full latency pending; replay follows descriptor baseline.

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

Running: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/wk-typed-store-9aa2fda47/image` (all cores). Sole controller `052645Z` has switched to the [verified register-store image](../../docs/history/wk-runs/wk-typed-store-image-9aa2fda47.md), unchanged configuration/limits, and current source including [U’s internal-map loader repair](../u-imports/map-ownership-20261011.md). [Complete compilation checkpoint/CSV](../../docs/history/wk-runs/wk-20261011T052645Z-compiler-checkpoint.md): **16029/20965**, +451 gained/0 lost; 276/403 auxiliaries. [First-failure movements/CSV](../../docs/history/wk-runs/wk-20261011T052645Z-compiler-migrations.md): CPU/context −573, with 442 compiled and 131 still failing. [Selected prior losses/CSV](../../docs/history/wk-runs/wk-early-losses-20261011T0634.md): 207/214 recovered; six pointer/one unchecked. [Mounted tail/CSV](../../docs/history/wk-runs/wk-early-losses-20261011T0642.md): 27/29 recovered, including `bpf_prog_load_check_attach` and `bpf_dynptr_from_skb_rdonly` (both selected-closed); two pointer rejections. [Next tail/CSV](../../docs/history/wk-runs/wk-early-losses-20261011T0704.md): 18/21 recovered; two pointer/one bounds rejection. [Further tail/CSV](../../docs/history/wk-runs/wk-early-losses-20261011T0716.md): 45/49 recovered; `bad_inode_rename2` selected-closed. [Latest tail/CSV](../../docs/history/wk-runs/wk-early-losses-20261011T0730.md): 35/37 recovered, 27 selected-closed. [Ready gains/CSV](../../docs/history/wk-runs/wk-ready-gains-20261011T0709.md): 27 compiled/7 admitted/7 selected-closed; 20 rejections. [Guest sysfs repair/CSV](../../docs/history/wk-runs/wk-guest-sysfs-20261011.md): identical-object `set_sched_topology` recovers; admitted control retained. Next snapshot mounts sysfs and invalidates old verdict protocols. Its whole-image admission/closure delta is pending. Descriptor image [a79e8e343](../../docs/history/wk-runs/wk-typed-store-image-a79e8e343.md) is built, read back and queued: 46 operations including twelve GS logical effects; same configuration/limits. Guest delta pending. The [initial paired stock/L1 result](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md) remains separate.
