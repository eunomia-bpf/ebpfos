# Whole-image batch

Last completed run: compiled **13896/20,965**; own-body admitted **2866/20,965**; closure-complete **2659/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +11 (14 gained/3 lost); own-body admitted +10 (10 gained/0 lost); closure-complete +9 (9 gained/0 lost). No per-rule attribution. [Named changes and CSV](../../docs/history/wk-runs/wk-20261010T110731Z-delta.md): ten admission gains, nine closure gains, no losses; all fourteen compilation gains remain dependency stops.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Initial compile-cache population: 7917.2s before reporting/audit; 13074 reused stock loads, 949 new KVM loads. Cached raw logs undergo the same named-body/closure audit. Single-pass whole-image replay of the prior `loop-counts.so`: 35.10 minutes including reporting/audit; compiled/admitted/closure deltas +0/+5/-1; 13701 reused stock loads, 336 new KVM loads. Raw timing: `results/wk-cache/single-pass-timing.json.gz`.

The few-minute incremental target remains unmet. Next snapshot `wk-20261010T132432Z` is running with the [unit-context/lazy extraction](../../docs/history/wk-runs/wk-20261010T110731Z-unit-context.md), [result transport](../../docs/history/wk-runs/wk-20261010T110731Z-result-compression.md), [packed bodies](../../docs/history/wk-runs/wk-20261010T110731Z-packed-cache-restore.md) and [cached-log packing](../../docs/history/wk-runs/wk-20261010T110731Z-packed-verdict-archive.md) changes. Their scoped controls preserve bodies/prototypes and raw verdicts; replacement end-to-end latency is pending. [One-plugin incremental replay request/CSV](../../docs/history/wk-runs/wk-20261010T132432Z-incremental-replay-request.md) is queued after this canonical snapshot completes; no replay has run yet. [Early integer-result feedback/CSV](../../docs/history/wk-runs/wk-20261010T132432Z-early-integer-results.md): `ns_to_timespec64` and `tnum_const` independently admitted in stock KVM, both selected leaf closures complete; 40.45s including selected extraction/compilation/preparation/loading, two fresh loads. This excludes the parent's build/image preparation and remaining inventory. U’s typed-store rule remains held; stock/L1 pairing awaits its corrected landing.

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
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 64 | V |
| inline assembly: locked opcode=OR8mi; atomic memory update requires typed storage or instruction-result binding | 61 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `native_sched_clock` 8770 (not compiled, U); `sched_clock` 8763 (not compiled, U); `bpf_trace_run1` 8592 (not compiled, SC); `bpf_trace_run2` 8591 (not compiled, SC); `bpf_trace_run3` 8582 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `software_node_get` 8.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T110731Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).
