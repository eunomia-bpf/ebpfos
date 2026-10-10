# Whole-image batch

Last completed run: compiled **13896/20,965**; own-body admitted **2866/20,965**; closure-complete **2659/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +11 (14 gained/3 lost); own-body admitted +10 (10 gained/0 lost); closure-complete +9 (9 gained/0 lost). No per-rule attribution. [Named changes and CSV](../../docs/history/wk-runs/wk-20261010T110731Z-delta.md): ten admission gains, nine closure gains, no losses; all fourteen compilation gains remain dependency stops.

Active `132432` [compilation/CSV](../../docs/history/wk-runs/wk-20261010T132432Z-compiler-checkpoint.md): **13,932 originals compiled (+36, zero losses)**; 217/344 auxiliaries. [Ready-object checkpoint/CSV](../../docs/history/wk-runs/wk-20261010T132432Z-ready-stock-checkpoint.md): **9,757 selected originals compiled / 2,337 own-body admitted / 2,203 closure-complete**; +34 admission/+33 closure, zero selected losses versus `110731`. It reuses 9,670 exact verdicts and performs 95 fresh stock loads, 162.76s before the independent 94.37s audit. Required asm/opcode rows, all 4,142 overlapping dependency ranks and named changes are retained there. The 11,208 other originals remain outside this comparison; full-image admission/closure delta is pending. Earlier [leaf gains](../../docs/history/wk-runs/wk-20261010T132432Z-early-leaf-gains.md), [nonleaf](../../docs/history/wk-runs/wk-20261010T132432Z-early-closed-nonleaf.md) and [regression](../../docs/history/wk-runs/wk-20261010T132432Z-early-regression-leaves.md) controls overlap this cohort. Selected clocks exclude whole-image phases.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Initial compile-cache population: 7917.2s before reporting/audit; 13074 reused stock loads, 949 new KVM loads. Cached raw logs undergo the same named-body/closure audit. Single-pass whole-image replay of the prior `loop-counts.so`: 35.10 minutes including reporting/audit; compiled/admitted/closure deltas +0/+5/-1; 13701 reused stock loads, 336 new KVM loads. Raw timing: `results/wk-cache/single-pass-timing.json.gz`.

The few-minute incremental target remains unmet. A [complete saved-evidence audit/CSV](../../docs/history/wk-runs/wk-20261010T132432Z-stream-audit-control.md) streams 42,069 raw members with identical results: peak RSS 6.56→4.44 GiB, clocks 82.48→83.06s; memory reduction only, zero new loads. Next snapshot `wk-20261010T132432Z` is running with the [unit-context/lazy extraction](../../docs/history/wk-runs/wk-20261010T110731Z-unit-context.md), [result transport](../../docs/history/wk-runs/wk-20261010T110731Z-result-compression.md), [packed bodies](../../docs/history/wk-runs/wk-20261010T110731Z-packed-cache-restore.md) and [cached-log packing](../../docs/history/wk-runs/wk-20261010T110731Z-packed-verdict-archive.md) changes. Their scoped controls preserve bodies/prototypes and raw verdicts; replacement end-to-end latency is pending. [One-plugin incremental replay request/CSV](../../docs/history/wk-runs/wk-20261010T132432Z-incremental-replay-request.md) is queued after this canonical snapshot completes; no replay has run yet. [Early leaf feedback/CSV](../../docs/history/wk-runs/wk-20261010T132432Z-early-leaf-gains.md): 28 newly compiled original leaves independently admitted in stock KVM, all selected closures complete; 23.36s selection/preparation/loading, 26 fresh loads and two reused verdicts. This excludes 415 pending leaves and the parent's whole-image compilation/preparation. U’s typed-store rule remains held; stock/L1 pairing awaits its corrected landing.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9359 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; memory instruction requires its lowering: TRAP | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 217 | U |
| loop_bound: infinite loop detected at insn # | 187 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 175 | V |
| verifier stopped at memory store without diagnostic | 147 | U |
| dependency binding unresolved | 125 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 115 | V |
| codegen: unimplemented opcode | 109 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 91 | V |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 91 | V |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 89 | P |
| codegen: unsupported argument ABI | 79 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 70 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 67 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `native_sched_clock` 8770 (not compiled, U); `sched_clock` 8763 (not compiled, U); `bpf_trace_run1` 8592 (not compiled, SC); `bpf_trace_run2` 8591 (not compiled, SC); `bpf_trace_run3` 8582 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `software_node_get` 8.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T110731Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).
