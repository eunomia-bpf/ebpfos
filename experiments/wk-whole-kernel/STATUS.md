# Whole-image batch

Last completed run: compiled **13875/20,965**; own-body admitted **2840/20,965**; closure-complete **2639/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +24 (25 gained/1 lost); own-body admitted +27 (30 gained/3 lost); closure-complete +34 (35 gained/1 lost). No per-rule attribution.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed rerun: 10240.0s before reporting/audit; 11161 reused stock loads, 2867 new KVM loads. Cached raw logs pass the named-body/closure audit. Losses: `sha256_blocks_generic` exceeds the backend stack limit; `btf_resolve_size`/`calculate_node_totalpages` stop before their bodies at instruction/jump budgets; `inat_get_avx_attribute` is rejected for map bounds and loses closure-complete. Single-pass whole-image replay of the prior `loop-counts.so`: 40.71 minutes including reporting/audit; compiled/admitted/closure deltas +0/+6/+0; 13397 reused stock loads, 631 new KVM loads. Raw timing: `results/wk-cache/single-pass-timing.json.gz`. Phase minutes: compile 11.38; preparation 6.37; stock/transport 13.75; audit 1.80; other preparation/report/cleanup 7.41. Afterward, 203 saturated-log observations reused in 113.8s with no KVM/compiler calls; eleven existing admissions and 192 unmeasured bodies retained. Post-fix full latency unmeasured. Three-root lazy-reader host control: 78.1→50.5s with byte-identical outputs ([analysis/CSV](../../docs/history/wk-runs/wk-20261010T073245Z-lazy-link-input.md)); active batch retains its frozen linker. Terminal preparation control: 384 unchanged loads restored in 2.59s versus 19.33s through stage caches, no compiler/KVM calls ([analysis/CSV](../../docs/history/wk-runs/wk-20261010T073245Z-terminal-preparation.md)). All 14037 ready preparations imported in 52.24s; independent audit matches every object/35034 logs, no compiler/KVM calls ([analysis/CSV](../../docs/history/wk-runs/wk-20261010T073245Z-terminal-preparation-import-final.md)). Post-cache one-plugin replay queued after this full batch; timing unmeasured ([request/control CSV](../../docs/history/wk-runs/wk-20261010T073245Z-replay-scheduling.md)).

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9330 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 222 | U |
| loop_bound: infinite loop detected at insn # | 185 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 175 | V |
| verifier stopped at memory store without diagnostic | 145 | U |
| dependency binding unresolved | 134 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 116 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 109 | V |
| codegen: unimplemented opcode | 106 | U |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 92 | V |
| codegen: unsupported argument ABI | 90 | V |
| inline assembly: opcode=STAC; instruction or operand lowering required | 89 | P |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 70 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 65 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 63 | V |
| inline assembly: opcode=OR8mi; instruction or operand lowering required | 61 | P |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8930 (not compiled, P); `__ebpfos_bound_apic_call_read` 8915 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8915 (not compiled, U); `_prb_read_valid` 8912 (not compiled, U); `__mod_zone_page_state` 8911 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T035509Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores). [Analysis/CSV](../../docs/history/wk-runs/wk-20261010T035509Z.md); [named delta/CSV](../../docs/history/wk-runs/wk-20261010T035509Z-delta.md); [single-plugin comparison/CSV](../../docs/history/wk-runs/wk-20261010T065157Z-comparison.md); [limited-log reuse/CSV](../../docs/history/wk-runs/wk-20261010T065157Z-limited-verdict-reuse.md).

Active batch compilation: **13885/20,965**, +10 gained/0 lost versus the completed baseline; Whole-image KVM/closure pending: 14037 ready loads, 74 preparation failures; 9912 verdicts reused / 4125 need KVM ([compile checkpoint/CSV](../../docs/history/wk-runs/wk-20261010T073245Z-compilation.md)). Early ten-gain stock cohort: 0 admitted, 1 own rejection, 9 unmeasured (8 dependency-not-compiled); preparation/stock phases 2.6/37.7s ([scoped analysis/CSV](../../docs/history/wk-runs/wk-20261010T073245Z-early-compile-gains.md)). Stock/L1 comparison held: U removed its diagnostic after a NULL-store/reload writer admitted an invalid destination (never executed). Source-derived views admit the real LRU writer and 64/64 effects match separate native IR, but do not resolve that counterexample ([control/CSVs](../u-imports/typed-store-source-views-20261010.md)). No typed-store kernel rule landed; stock guest retained. Frozen-compiler paired support is ready ([host diagnostics/CSV](../../docs/history/wk-runs/wk-20261010T073245Z-kernel-comparison-controls.md)).
