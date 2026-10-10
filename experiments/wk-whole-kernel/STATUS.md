# Whole-image batch

Completed: compiled **13851/20,965**; own-body admitted **2813/20,965**; closure-complete **2605/20,965**. All-eBPF boot/BusyBox untested.

Delta, same IR/BTF/guest: compiled -42 (17 gained/59 lost); own-body admitted -16 (37 gained/53 lost); closure-complete +3 (23 gained/20 lost). Per-rule attribution unavailable.

LLVM 18.1.3/canonical IR/BTF; stock `2d3e88d9f` KVM, unchanged limits. Named-global verdicts count despite later callee rejection. Real callees stay global; static compiler helpers use caller context. Body/binding gaps and pre-body stops: unmeasured. No placeholders/entry execution.

Batch `035509` compiled **13,875/20,965 originals** (+24; 25 gained/one lost), 226/357 auxiliaries. Lost `sha256_blocks_generic`: codegen BPF stack limit (U). Stock verification active; full admission/closure deltas pending. Compile-only failures 7114→7090: largest causes unchanged; OR8mi 82→61; 45 RMW bodies still need pointer proofs/bindings. Source-graph missing dependencies block 9119 compiled originals (+21). Selected KVM checkpoint: 4/25 compilation gains admitted (including `bpf_ebpfos_x86_rdseed64`); 21 dependency not compiled. Last gain `show_stat`: own body unchecked, compiled extern `arch_irq_stat_cpu` unresolved; one-load stock phase 8.30s. Selected stock phases are not single-rule reruns. Compile phase: 2043.3s across multiple changed artifacts, 9268 reused codegen results. Unchanged restore: terminal outcomes 168.3s versus prior per-stage 579.3s; all 21,322 rows and 14,101 objects/typed units match. Seed import 119.7s separate, zero compiler/KVM calls. Unchanged preparation subset: 8,604 objects restored in 257.0s (4.28min), every ELF matched; zero compiler/KVM calls. Recursive source closures: all 21,322 roots matched; compiled-root walks 126.2s→2.65s including construction, zero compiler/KVM calls. Unchanged verdict subset: 10,849 exact stock records reused in 23.9s, zero new KVM/compiler calls; selection/audits excluded. Changed-rule total pending. Trial `033216` stopped at 728.4s on damaged cache output; timing incomplete. Cache outputs/modes and archive metadata repaired; analysis/CSV precede cleanup; 90 host tests passed; queued replay adopts current orchestration after baseline completion.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9309 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; instruction or operand lowering required | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 214 | U |
| loop_bound: infinite loop detected at insn # | 185 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 171 | V |
| verifier stopped at memory store without diagnostic | 146 | U |
| dependency binding unresolved | 134 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 119 | V |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 110 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 108 | V |
| codegen: unimplemented opcode | 106 | U |
| codegen: unsupported argument ABI | 90 | V |
| inline assembly: opcode=STAC; instruction or operand lowering required | 89 | P |
| inline assembly: opcode=OR8mi; instruction or operand lowering required | 82 | P |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 69 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 64 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 63 | V |

Blocked compiled functions (overlap): uncompiled `sized_strscpy` 8910 (P), `copy_from_kernel_nofault` 8895 (U), `_prb_read_valid` 8892 (U), `__mod_zone_page_state` 8891 (U); unavailable body/binding `__ebpfos_bound_apic_call_read` 8895 (SC). Unresolved compiled-function externs (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

Closure-complete conjoins recorded source/auxiliary verdicts; open edges block it. `results/wk-20261010T001808Z/summary.json.gz` retains ranks; adjacent per-function/verdict tables and compressed KVM logs. Completed logs/rows/link records: gzip-member ZIPs; objects/units discarded. Two completed raw runs/history retained. Cache repair evidence: `results/wk-cache-faults-20261010/`. Abandoned trial `033216` retains its compilation-only table/log bundles; generated object/unit payloads removed (2.67 GB).

[Full report/rounds](../../docs/history/2026-10-10-wk-whole-kernel-rounds.md#cache-recovery-report-before-condensation). [Cleanup audit](../../results/docs-cleanup-wk-cache-recovery-report-20261010.tar.gz); [CSV](cleanup-wk-cache-recovery-report.csv). [Cache controls/data](../../docs/history/2026-10-10-wk-cache-controls.md). [Batch analysis/CSV](../../docs/history/wk-runs/wk-20261010T001808Z.md); [active partial record](../../docs/history/wk-runs/wk-20261010T035509Z.md); [selected gains/data](../../docs/history/wk-runs/wk-gains-20261010T044009Z.md); [warm restore/data](../../docs/history/wk-runs/wk-20261010T035509Z-compile-reuse.md); [remaining gains/data](../../docs/history/wk-runs/wk-gains-20261010T051208Z.md); [terminal reuse/data](../../docs/history/wk-runs/wk-20261010T035509Z-terminal-reuse.md). [RDSEED gain/data](../../docs/history/wk-runs/wk-gains-20261010T053749Z.md). [Last gain/data](../../docs/history/wk-runs/wk-gains-20261010T054642Z.md). [Preparation reuse/data](../../docs/history/wk-runs/wk-20261010T035509Z-ready-preparation-reuse.md). [Current compiler causes/blockers](../../docs/history/wk-runs/wk-20261010T035509Z-compiler-clusters.md). [Recursive closure reuse/data](../../docs/history/wk-runs/wk-20261010T035509Z-graph-reuse.md). [Verdict reuse/data](../../docs/history/wk-runs/wk-20261010T035509Z-verdict-reuse.md).
