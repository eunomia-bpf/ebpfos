# Whole-image batch

Last completed run: compiled **13893/20,965**; own-body admitted **2829/20,965**; closure-complete **2602/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +0 (0 gained/0 lost); own-body admitted +20 (21 gained/1 lost); closure-complete +18 (18 gained/0 lost). No per-rule attribution.

Active `wk-20261010T001808Z`: compilation audited **13851/20,965**, delta **-42 (17 gained/59 lost)** against the last completed run. 58 losses need typed CPU/context storage binding (P); one exceeds BPF stack (U). Eight previously admitted and five previously closure-complete functions now fail compilation. Stock admission and closure verdicts remain pending. [Full compiler cause rank](../../results/wk-20261010T001808Z/compiler-clusters.json.gz). [Compile delta and names](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz); [independent ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).

Active source graph: **9,072 compiled functions reach an uncompiled callee**; 9,098 reach any missing/unavailable/indirect dependency (overlapping sets). Compilation-stage blocking rank: `sized_strscpy` 8,752 (P); `__ebpfos_bound_apic_call_read` 8,737 (unavailable, SC); `copy_from_kernel_nofault` 8,737 (P); `_prb_read_valid` 8,734 (P); `__mod_zone_page_state` 8,733 (P). This is a structural ranking, with admission/closure pending. [Full current rank and reachability checks](../../results/wk-20261010T001808Z/compilation-dependency-ranking.json.gz).

| Current compile-only normalized cause | Functions | Owner |
|---|---:|---|
| inline assembly: typed CPU/context storage binding required | 3675 | P |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 223 | P |
| inline assembly: Linux exception recovery (MOVSB, type 3) | 129 | P |
| codegen: unimplemented opcode | 106 | U |

Completed-run loss: `bpf_prog_ksym_find` is unmeasured: the driver reaches the stock 8,193-jump limit before its body (U); compiled body remains 15 instructions. No closure loss.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

| Completed-run normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9334 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3609 | P |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 228 | P |
| verifier_limit: The sequence of # jumps is too complex. | 196 | U |
| loop_bound: infinite loop detected at insn # | 187 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 165 | V |
| verifier stopped at memory store without diagnostic | 148 | U |
| codegen: unimplemented opcode | 106 | U |

Completed-run missing callees ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8941 (P); `__ebpfos_bound_apic_call_read` 8923 (unavailable body/binding, SC); `copy_from_kernel_nofault` 8923 (P); `_prb_read_valid` 8920 (P); `ktime_get_with_offset` 8918 (SC).

Open: missing bodies/bindings and open edges block closure coverage. Full diagnostics, examples and named-callee rankings: [results/wk-20261009T212020Z/summary.json.gz](../../results/wk-20261009T212020Z/summary.json.gz). All-eBPF execution and whole-image single-rule timing remain unmeasured. P9 cache: 68 tests pass; population `wk-20261010T001808Z` has completed compilation; load preparation is active. Single-pass timing follows automatically, with compilation/load preparation/stock-verdict/audit phases recorded. Rebuildable compressed cache blobs use host scratch; raw evidence stays on the shared volume. Two-function KVM control: cold 1.864s, warm 0.009s (bounded control). WK is the sole full-run owner.

[Full technical record and rounds](../../docs/history/2026-10-10-wk-whole-kernel-rounds.md#status).
