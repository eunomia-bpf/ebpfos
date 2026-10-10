# Whole-image batch

Completed `212020`: **13,893/20,965 compiled; 2,829 own-body admitted; 2,602 closure-complete**. Delta: compiled 0; admitted +20 (21 gained/one lost); closed +18 (18 gained/zero lost). Attribution unavailable; all-eBPF boot/BusyBox untested.

Active `wk-20261010T001808Z`: **13,851 compiled**, -42 (17 gained/59 lost). Losses: 58 typed CPU/context storage, one BPF stack (U). Eight formerly admitted/five closed fail compilation; full admission/closure pending. [Causes](../../results/wk-20261010T001808Z/compiler-clusters.json.gz), [names/delta](../../results/wk-20261010T001808Z/compiler-function-delta.json.gz), [ELF audit](../../results/wk-20261010T001808Z/compiled-object-audit.json.gz).

Ready checkpoint: **1,854/7,810 originals own-body admitted**; cohort delta -2 (12 gained/14 lost): nine own-body stops (eight offset rejections/one without terminating diagnostic), five unmeasured. Seven auxiliary loads: six admitted. 7,305 reused raw verdicts plus 512 new KVM records; 7,782 reusable, 35 saturated logs uncached. Remaining overlap loads await full batch. [Summary/audit](../../results/wk-ready-stock-20261010/summary.json.gz), [named losses](../../results/wk-ready-stock-20261010/cohort-losses.json.gz). Full delta pending.

Compilation gains: **13/17 load attempts: one own-body admitted; 12 unmeasured**. Nine dependency stops: 9.554s; verdicts reusable. `mod_node_page_state` blocks six and `down_write` one (U); two open-group loads lack compiled callees. [Coverage](../../results/wk-compile-gains-stock-20261010/compilation-gain-coverage.json.gz), [observed callees](../../results/wk-compile-gains-stock-20261010/observed-load-symbols.json.gz). [Earlier three](../../results/wk-newly-compiled-stock-20261010/summary.json.gz) unmeasured: open groups/callee ABI stop (one saturated log).

Active graph: 9,072 compiled roots reach uncompiled callees; 9,098 reach missing/unavailable/indirect dependencies (overlap). Blockers: `sized_strscpy` 8,752 (P); `__ebpfos_bound_apic_call_read` 8,737 (unavailable, SC); `copy_from_kernel_nofault` 8,737 (P); `_prb_read_valid` 8,734 (U); `__mod_zone_page_state` 8,733 (U). [Full rank/checks](../../results/wk-20261010T001808Z/compilation-dependency-ranking.json.gz).

| Current compilation cause | Functions | Owner |
|---|---:|---|
| assembly: typed CPU/context storage binding required | 3675 | U |
| types: unresolved indirect call targets before BPF codegen | 2168 | SC |
| assembly: opcode=TRAP; instruction or operand lowering required | 223 | P |
| assembly: Linux exception recovery (MOVSB, type 3) | 129 | P |
| codegen: unimplemented opcode | 106 | U |

Canonical LLVM 18.1.3 IR/BTF; stock `2d3e88d9f` KVM, unchanged limits. Named-global success counts despite later callee rejection; statics use caller context. Missing bodies/bindings/interrupted checks unmeasured; no placeholders/entry execution.

| Completed-run cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9334 | P/U/V/SC (callees) |
| assembly: typed CPU/context storage binding required | 3609 | U |
| types: unresolved indirect call targets before BPF codegen | 2168 | SC |
| assembly: opcode=TRAP; instruction or operand lowering required | 228 | P |
| verifier_limit: The sequence of # jumps is too complex. | 196 | U |
| loop_bound: infinite loop detected at insn # | 187 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 165 | V |
| verifier stopped at memory store without diagnostic | 148 | U |
| codegen: unimplemented opcode | 106 | U |

Completed loss: `bpf_prog_ksym_find` unmeasured: driver 8,193 jumps before its 15-instruction body (U); no closure loss. Blockers: `sized_strscpy` 8,941 (P); `__ebpfos_bound_apic_call_read` 8,923 (unavailable, SC); `copy_from_kernel_nofault` 8,923 (P); `_prb_read_valid` 8,920 (U); `ktime_get_with_offset` 8,918 (SC); sets overlap.

**Open:** bodies/bindings/edges, all-eBPF execution/timing. [Completed diagnostics](../../results/wk-20261009T212020Z.tar.gz). P9: 74 tests pass; scoped deltas join source names ([scope audit](../../results/wk-ready-stock-20261010/cohort-scope-control.json.gz)); preparation complete: 14,004 load candidates, 10,208 reused verdicts/3,796 KVM loads. A [guest memory panic](../../docs/lessons/guest-memory-without-host-oom.md) left missing records for individual retries; full delta/timing pending. Completed checkpoint objects/units deleted. Timing: compilation/preparation/verdict/audit. Compressed cache: host scratch; raw: shared disk. Two-function KVM: cold 1.864s, warm 0.009s (bounded). [12 unchanged load preparations](../../results/wk-cache-preparation-controls-20261010/result.json.gz): 1.584s, identical ELF, zero compiler/KVM calls (bounded). WK alone runs full batches.

[Full report/rounds](../../docs/history/2026-10-10-wk-whole-kernel-rounds.md#compilation-gain-stock-report-before-condensation). [Preservation audit](../../results/docs-cleanup-wk-gain-stock-report-20261010.tar.gz).
