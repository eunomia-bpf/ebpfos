# Whole-image batch

Last completed run: compiled **13932/20,965**; own-body admitted **2904/20,965**; closure-complete **2696/20,965**. All-eBPF boot/BusyBox untested.

Delta from previous full run on the same IR/BTF/guest image: compiled +36 (36 gained/0 lost); own-body admitted +38 (38 gained/0 lost); closure-complete +37 (37 gained/0 lost). No per-rule attribution. [Named changes and CSV](../../docs/history/wk-runs/wk-20261010T132432Z-delta.md); earlier overlapping partial controls are superseded.

Canonical LLVM 18.1.3 IR/BTF; stock Linux `2d3e88d9f` KVM, limits unchanged. Own-body admission is the stock named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Content-addressed rerun: 7185.3s before reporting/audit; 14021 reused stock loads, 54 new KVM loads. Cached raw logs undergo the same named-body/closure audit. This includes one-time unit-context cache migration (21,308 compile misses/1 hit); final clock 7,493.10s, not single-rule latency. Single-pass whole-image replay of the prior `loop-counts.so`: 35.10 minutes including reporting/audit; compiled/admitted/closure deltas +0/+5/-1; 13701 reused stock loads, 336 new KVM loads. Raw timing: `results/wk-cache/single-pass-timing.json.gz`.

The few-minute target remains unmet. The [initial replay/CSV](../../docs/history/wk-runs/wk-20261010T152947Z-start.md) was stopped before KVM: a live assembly catalog added eleven helpers. [Repair/CSV](../../docs/history/wk-runs/wk-20261010T152947Z-prepared-input-repair.md) freezes the baseline derived input; 114 host tests pass. The [corrected replay](../../docs/history/wk-runs/wk-20261010T155611Z-start.md) has identical inputs. [Completed compilation/CSV](../../docs/history/wk-runs/wk-20261010T155611Z-compiler-checkpoint.md): 13,932 originals/217 auxiliaries, zero compilation changes; checkpoint 622.90s before load preparation. Grouped optimize invalidation executes 17,964 stages; content reuse reduces fresh codegen to 2,450. Full KVM/audit clock and admission delta remain pending. U’s typed-store rule is withdrawn; stock/L1 pairing awaits its corrected landing. [Saved-evidence audit/CSV](../../docs/history/wk-runs/wk-20261010T132432Z-stream-audit-control.md): identical raw members/results, peak RSS 6.56→4.44 GiB, clocks 82.48→83.06s; zero new loads.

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
