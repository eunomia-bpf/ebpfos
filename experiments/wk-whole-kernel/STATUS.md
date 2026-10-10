# Whole-image batch

Last completed run: compiled **13885/20,965**; own-body admitted **2856/20,965**; closure-complete **2650/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +10 (10 gained/0 lost); own-body admitted +16 (17 gained/1 lost); closure-complete +11 (12 gained/1 lost). No per-rule attribution.

Active [compile-only checkpoint](../../docs/history/wk-runs/wk-20261010T110731Z-compiler-checkpoint.md): 13896 originals compiled, +11 (14 gained/3 lost); complete stock/closure pending. [Selected stock checkpoints](../../docs/history/wk-runs/wk-20261010T110731Z-early-ready-stock-tail.md): all 14 compilation gains have dependency stops; changed `init_scattered_cpuid_features` restores named admission and leaf closure. Thirteen/two loads take 10.03/6.29s, excluding selection and parent compilation/preparation. All original input hashes changed; identical printed `to_ratio` IR has different unused context metadata registrations. Compilation consumed 2319s; full latency pending. [Unit-context fix](../../docs/history/wk-runs/wk-20261010T110731Z-unit-context.md): 64 full-IR comparisons and nine host controls pass; normalized old/new `to_ratio` inputs reuse an identical full-pipeline object. Next snapshot adopts it. [Result transport control](../../docs/history/wk-runs/wk-20261010T110731Z-result-compression.md): stock KVM gzip/zstd medians 14.84/6.89s with identical records; one actual named-body integration passes. Next snapshot adopts the codec. [Packed restore control](../../docs/history/wk-runs/wk-20261010T110731Z-packed-cache-restore.md): unchanged host subset 2.74–2.91/2.28–2.54s, exact body/log equality; next snapshot adopts it. [Cached-log packing](../../docs/history/wk-runs/wk-20261010T110731Z-packed-verdict-archive.md): 192 real triplets, writes 0.48/0.034s; exact tar bytes, queued records 164/4.35 MB. Next snapshot adopts it. Few-minute rerun timing remains pending.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Incremental one-plugin replay: **35.10 minutes** end to end; 13701 verdicts reused (122 capacity-limited), 336 new KVM loads, including 78 unchanged saturated logs. Diagnostic variant: 13885/2861/2649, delta 0/+5/−1; `tk_xtime_add` loses admission and closure. Compilation/preparation/stock/audit: 654/318/691/91s; the few-minute target remains unmet. [Named comparison and CSV](../../docs/history/wk-runs/wk-20261010T103220Z-comparison.md). Canonical [named gains/losses](../../docs/history/wk-runs/wk-20261010T073245Z-delta.md) include the `init_scattered_cpuid_features` loss. All 138 missing saturated-log records were subsequently [imported and byte-audited](../../docs/history/wk-runs/wk-20261010T103220Z-limited-import.md), with zero compiler/KVM calls. Sole watcher runs `wk-20261010T110731Z` with the cache reload repair; pending results are excluded. [Lazy extraction](../../docs/history/wk-runs/wk-20261010T110731Z-lazy-unit-extraction.md): 64 actual units byte-identical; scoped eager/lazy 93.76/44.16s, eight host controls pass. Next snapshot adopts it; current run remains frozen. U’s typed-store rule is not landed; stock/L1 pairing remains pending.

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

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).
