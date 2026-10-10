# Whole-image batch

Last completed run: compiled **13932/20,965**; own-body admitted **2904/20,965**; closure-complete **2696/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +36 (36 gained/0 lost); own-body admitted +38 (38 gained/0 lost); closure-complete +37 (37 gained/0 lost). No per-rule attribution.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed canonical rerun: 7185.3s before reporting/audit; final 7,493.10s includes one-time unit-context cache migration. 14021 reused stock loads, 54 new KVM loads. Prior `loop-counts.so` whole-image replay: 25.34 minutes including reporting/audit; deltas +0/+5/-1; 13696 reused stock loads, 379 new loads. [Report stream control/CSV](../../docs/history/wk-runs/wk-20261010T155611Z-report-stream-control.md): unchanged verdicts, peak host memory 7.16→2.00 GiB, no measured speedup. [Extraction range control/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-extraction-window.md): all 21,320 units/graphs unchanged, readers 672→176, 8.59-minute host extraction only; complete rerun clock pending. Raw timing: `results/wk-cache/single-pass-timing.json.gz`.

The few-minute target remains unmet. [Completed frozen-input replay/CSV](../../docs/history/wk-runs/wk-20261010T155611Z-delta.md): 13,932 compiled / 2,909 admitted / 2,695 closed, deltas +0/+5/-1 versus the canonical counts above. Six admission gains; `tk_xtime_add` loses admission/closure (infinite loop at insn 35). This changes one plugin containing two passes, not an isolated heuristic. [Input-drift repair/CSV](../../docs/history/wk-runs/wk-20261010T152947Z-prepared-input-repair.md) freezes the actual derived input. U’s typed-store rule is withdrawn; stock/L1 pairing awaits its corrected landing. [Current-source compilation/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-compiler-checkpoint.md): 13,964 emitted (+32, no losses). [Early stock feedback/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-early-gains-4.md): all 32 gains; `build_open_how` admitted/closed, 27 missing dependencies, two named rejections, two entry stops; `rtc_ktime_to_tm` hits 36-byte access/16-byte map before its body check. 31 reused/one fresh load in 7.95s (ready objects only). [Driver storage repair/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-driver-sret-storage.md) admits RTC and its real callee with unchanged Linux instructions; next-batch adoption pending. Full admission/closure pending.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9355 | P/U/V/SC (callees) |
| inline assembly: typed CPU/context storage binding required | 3711 | U |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2168 | SC |
| inline assembly: opcode=TRAP; memory instruction requires its lowering: TRAP | 252 | P |
| verifier_limit: The sequence of # jumps is too complex. | 215 | U |
| loop_bound: infinite loop detected at insn # | 187 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 176 | V |
| verifier stopped at memory store without diagnostic | 147 | U |
| dependency binding unresolved | 134 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 117 | V |
| codegen: unimplemented opcode | 109 | U |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 91 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 90 | V |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 89 | P |
| codegen: unsupported argument ABI | 75 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 70 | V |
| inline assembly: Linux exception recovery (RDMSR, type 9) | 68 | P |
| verifier_limit: BPF program is too large. Processed # insn | 67 | U |
| linked_types: LLVM ERROR: nonnull memory ABI: caller must statically prove a non-null object | 64 | V |
| inline assembly: locked opcode=OR8mi; atomic memory update requires typed storage or instruction-result binding | 61 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `sized_strscpy` 8952 (not compiled, P); `__ebpfos_bound_apic_call_read` 8937 (unavailable body or binding, SC); `copy_from_kernel_nofault` 8937 (not compiled, U); `_prb_read_valid` 8934 (not compiled, U); `__mod_zone_page_state` 8933 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `acpi_fwnode_device_is_available` 14; `rcu_sr_normal_gp_cleanup_work` 11; `ftrace_stub` 9.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261010T132432Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch` (all cores).
