# Whole-image batch

Last completed run: compiled **13964/20,965**; own-body admitted **2910/20,965**; closure-complete **2699/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +32 (32 gained/0 lost); own-body admitted +6 (6 gained/0 lost); closure-complete +3 (3 gained/0 lost). No per-rule attribution.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed multi-artifact rerun: 117.46 minutes at final cache close, including reporting/audit/publication and raw retention; source-key preflight, later cache collection/build cleanup excluded. 13652 exact stock verdicts reused, 465 fresh KVM loads. Prior `loop-counts.so` whole-image replay: 25.34 minutes including its full workflow, deltas +0/+5/-1; 13696 reused/379 fresh loads. The few-minute target remains unmet. [Deferred-member control/CSV](../../docs/history/wk-runs/wk-20261010T181917Z-deferred-members.md) removes unused preparation files with identical cached loads; full latency pending. [Extraction control/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-extraction-window.md) reduces readers 672→176 with unchanged units/graphs; the active run adopts it. [Baseline-audit control/CSV](../../docs/history/wk-runs/wk-20261010T181917Z-audit-gradient-control.md) reduces retained memory 7.64→5.78 GiB with the full named delta unchanged. Raw clocks: `results/wk-cache/single-pass-timing.json.gz` and the completed run’s cache metrics.

[Completed delta/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-delta.md): admissions gained `acpi_is_pnp_device`, `build_open_how`, `copy_cpu_funcs`, `in_gate_area`, `set_sched_topology`, `topology_reset_possible_cpus_up`; the second, third and sixth are also closed gains. No losses. The active [compilation checkpoint/CSV](../../docs/history/wk-runs/wk-20261010T181917Z-compiler-checkpoint.md) retains 13,964 compiled originals (+0, no losses); four first failures change, and the new source-graph edge to `acpi_wakeup_cpu` raises `memremap` reach 15→8,974. The [early stock check/CSV](../../docs/history/wk-runs/wk-20261010T181917Z-early-ready-stock.md) admits all three selected bodies; `rtc_ktime_to_tm` and `inat_get_xop_attribute` gain selected admission/closure. Its 43.62s excludes whole-image compilation; full admission/closure remain pending. It includes the [SRet driver repair/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-driver-sret-storage.md); the completed headline retains the frozen driver. U’s generic typed-store rule is pushed as `094d11884`; a [clean committed-image build/CSV](../../docs/history/wk-runs/wk-typed-store-image-094d11884.md) is ready with canonical configuration and unchanged limits; the [interrupted attempt](../../docs/history/wk-runs/wk-typed-store-image-094d11884-recovery.md) is retained. The sole controller is queued to switch after the stock audit, freeze that compiler and publish both arms. No L1 verdict yet.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9490 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; memory instruction requires its lowering: TRAP | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 219 | U |
| loop_bound: infinite loop detected at insn # | 190 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 179 | V |
| verifier stopped at memory store without diagnostic | 148 | U |
| pointer_provenance: # invalid mem access 'scalar' | 120 | V |
| codegen: unimplemented opcode | 109 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 90 | V |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 90 | V |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 89 | P |
| codegen: unsupported argument ABI | 75 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 70 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 68 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 63 | V |
| inline assembly: locked opcode=OR8mi; atomic memory update requires typed storage or instruction-result binding | 61 | U |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 60 | P |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 9174 (not compiled, P); `sized_strscpy` 9162 (not compiled, P); `copy_from_kernel_nofault` 9147 (not compiled, U); `__ebpfos_bound_apic_call_read` 9146 (unavailable body or binding, SC); `do_swap` 9146 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T162136Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).
