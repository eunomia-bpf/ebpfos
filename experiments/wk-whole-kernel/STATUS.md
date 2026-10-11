# Whole-image batch

Last completed run: compiled **17638/20,965**; own-body admitted **3012/20,965**; closure-complete **2784/20,965**. All-eBPF boot/BusyBox untested.

Compiler/image-context delta versus `wk-20261011T145603Z`: compiled +13 (13 gained/0 lost); own-body admitted +34 (34 gained/0 lost); closure-complete +31 (31 gained/0 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution. [Named delta/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-completed-name-delta.md): only `amd_fill_cpuid4_info` admits/closes among the 13 new emissions. Other own gains recover 23 rejected and ten previously unchecked bodies; `ct_kernel_enter`, `ct_nmi_enter`, `ct_nmi_exit` remain admitted without closure.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2cb639d4f871` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Cold context population: 176.09 minutes before reporting/audit; **181.88 minutes** through first publication/retention, before cache pruning. **17822 fresh KVM loads / eight exact reused receipts / 398 archives**. All logs pass the named-body/closure audit; 259 missing records recovered individually with unchanged limits. [Completed analysis/CSV](../../docs/history/wk-runs/wk-20261011T175901Z.md).

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 12715 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2189 | SC |
| inline assembly: typed CPU/context storage binding required | 347 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 339 | V |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 306 | P |
| verifier_limit: The sequence of # jumps is too complex. | 214 | U |
| loop_bound: infinite loop detected at insn # | 193 | U |
| inline assembly: opcode=STAC; effect instruction requires its lowering: STAC | 150 | P |
| pointer_provenance: # invalid mem access 'scalar' | 128 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 113 | V |
| inline assembly: opcode=RDMSR; exception recovery required at offset 0: type/data 9, fixup section .text offset 2 | 97 | P |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 97 | V |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 86 | P |
| other: pointer store: destination is not writable | 85 | V |
| inline assembly: opcode=CALL64pcrel32; call requires a linked scalar C register ABI | 70 | V |
| verifier_limit: BPF program is too large. Processed # insn | 70 | U |
| inline assembly: opcode=WRMSR; exception recovery required at offset 0: type/data 8, fixup section .text offset 2 | 62 | P |
| return_abi: At subprogram exit the register # is not a scalar value (map_value) | 54 | V |
| offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 52 | V |
| codegen: unimplemented opcode | 0 | U |

Blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `_copy_from_user` 12656 (not compiled, P); `copy_from_kernel_nofault` 12631 (not compiled, V); `__ebpfos_bound_apic_call_read` 12629 (unavailable body or binding, SC); `__ebpfos_bound_apic_call_write` 12628 (unavailable body or binding, SC); `__mod_zone_page_state` 12625 (not compiled, U). Unresolved extern bindings to compiled functions (SC): `strlen` 1.

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause, diagnostic, idiom and named-callee rankings: `results/wk-20261011T175901Z/summary.json.gz`; per-function table and subprogram verdicts alongside compressed KVM logs. Completed runs bundle compiler logs, rows and link records as ZIPs of original gzip members and discard load objects/units; only two completed raw runs remain, with historical comparison tables retained.

Sole watcher PID 4042110 is preparing loads for `wk-20261011T210138Z`; full admission/closure pending. [Compiler checkpoint/CSV](../../docs/history/wk-runs/wk-20261011T210138Z-compiler-checkpoint.md): 17643/20965 originals emit (+5/0 losses), 442/518 auxiliaries; 182 late call edges retained. [Two-root KVM/CSV](../../docs/history/wk-runs/wk-20261011T210138Z-ready-kvm.md): 2 compiled/2 admitted/2 closed; `init_scattered_cpuid_features` retained, `alt_reloc_selftest` newly admitted. [Changed-leaf KVM/CSV](../../docs/history/wk-runs/wk-20261011T210138Z-changed-ready-regressions.md): 7/6/6; `llc_count_cores` loses admission to an infinite loop (U), six retained. [Accounting caller/callee KVM/CSV](../../docs/history/wk-runs/wk-20261011T210138Z-account-system-gain.md): 2/2/2, `account_system_time` newly admitted with its real `account_guest_time` callee. [Nofault/CSV](../../docs/history/wk-runs/wk-20261011T210138Z-nofault-preparation.md): 3/2/2; caller preparation stops on typed CPU/context MOV64rm, both callees admit. Four cohorts: 14/12/12, 13 fresh loads. P9: 16332 reused/1843 fresh codegen stages; 21483 terminal reevaluations after changed lowering inputs. [Handoff/CSV](../../docs/history/wk-runs/wk-20261011T210138Z-start.md): seven changed compiler artifacts. Configuration: 16 jobs, batch 128, six preparation workers, L1 image/library, four CPUs/4 GiB, unchanged limits. P9 uses reached-input/full-ELF contexts; [preparation repair/CSV](../../docs/history/wk-runs/wk-20261011T210138Z-preparation-context.md) is queued; [CPU/RAM repair/CSV](../../docs/history/wk-runs/wk-20261011T175901Z-guest-cache-context.md) is included. [Paired stock/L1 run/CSV](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md) remains published. No canonical copies; compressed raw only.
