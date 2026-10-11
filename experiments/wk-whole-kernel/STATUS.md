# Whole-image batch

Last completed run: compiled **17625/20,965**; own-body admitted **2978/20,965**; closure-complete **2753/20,965**. All-eBPF boot/BusyBox untested.

Compiler/image-context delta versus `wk-20261011T115921Z`: compiled +377 (377 gained/0 lost); own-body admitted +3 (3 gained/0 lost); closure-complete +0 (0 gained/0 lost). [Named delta/CSV](../../docs/history/wk-runs/wk-20261011T145603Z-completed-name-delta.md): `acpi_gpe_set_masked_gpes`, `atkbd_set_force_release`, `stable_page_flags` recover prior nonnull-ABI preparation stops; none closes. None of the 377 new emissions admits. Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `750abad6919b` KVM, limits unchanged. Frozen loader uses canonical libbpf without L1 field-access transport; matching-library field-authority measurement remains pending. [Library readback/CSV](../../docs/history/wk-runs/wk-20261011T145603Z-loader-library-readback.md). Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Cold context population: 176.50 minutes before reporting/audit; **182.46 minutes** through first publication/retention, before cache pruning. **17817 fresh KVM loads / 397 archives**, 0 reused; 259 missing records recovered individually with unchanged limits. All saved logs pass the named-body/closure audit. [Completed analysis/CSV](../../docs/history/wk-runs/wk-20261011T145603Z.md).

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 12705 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2189 | SC |
| inline assembly: typed CPU/context storage binding required | 362 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 338 | V |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 306 | P |
| verifier_limit: The sequence of # jumps is too complex. | 224 | U |
| loop_bound: infinite loop detected at insn # | 194 | U |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 150 | P |
| pointer_provenance: # invalid mem access 'scalar' | 127 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 113 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 102 | V |
| inline assembly: opcode=RDMSR; exception recovery required at offset 0: type/data 9, fixup section .text offset 2 | 97 | P |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 86 | P |
| other: pointer store: destination is not writable | 86 | V |
| inline assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI | 70 | V |
| verifier_limit: BPF program is too large. Processed # insn | 69 | U |
| inline assembly: opcode=WRMSR; exception recovery required at offset 0: type/data 8, fixup section .text offset 2 | 62 | P |
| return_abi: At subprogram exit the register # is not a scalar value (map_value) | 60 | V |
| offset_bounds: math between map_value pointer and register with unbounded min value is not allowed | 53 | V |
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 12644 (not compiled, P); `copy_from_kernel_nofault` 12619 (not compiled, V); `__ebpfos_bound_apic_call_read` 12617 (unavailable body or binding, SC); `__ebpfos_bound_apic_call_write` 12616 (unavailable body or binding, SC); `__mod_zone_page_state` 12613 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T145603Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Sole watcher PID 4042110 is running `wk-20261011T175901Z`: **17638/20965 originals compiled (+13 gained/0 lost), 440/516 auxiliaries**; full own-body/closure pending. Incomplete batches 88/97 have distinct [transport failures/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-transport-readback.md). [Compiler delta/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-compiler-delta.md): CPU/context 117→102; 13 emit, two move to MUL32r/VERWm. Twelve gains remain dependency-not-compiled; [focused KVM/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-ready-gain.md) admits/closes the sole ready complete-source gain `amd_fill_cpuid4_info` (selected 1/1/1; one fresh load, exact receipt saved). Setup/compiler checkpoint 38.49 minutes, 0 terminal reuse. Matching L1 image `2cb639d4f871`, loader transports field authority; [handoff/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-start.md). Configuration delta zero; 16 jobs, batch 128, six preparation workers. [P9 control/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-lowering-context.md): image/library-only lowering receipts migrate/reuse; BTF/settings/full-ELF contexts still invalidate. 232 host controls pass. [Regression KVM/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-regression-checkpoint.md): four bodies retain selected 4/1/1. [Callee tail/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-regression-callee-tail.md): `regsafe`/`regs_exact` retain named admissions (2/2/0); both loads fail in `check_ids`, so neither closes. Linked variants recorded. [Final regression/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-regression-inat-tail.md): `inat_get_avx_attribute` retains 1/1/1; seven tracked roots total 7/4/2, zero gains/losses; exact receipts saved. [Guest-cache readback/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-guest-cache-context.md): next-boundary keys include actual CPU/RAM; recorded matching guests migrate legacy receipts. External 1-GiB verdicts are excluded; WK stays four CPUs/4 GiB. [Paired stock/L1 run/CSV](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md) remains published.
