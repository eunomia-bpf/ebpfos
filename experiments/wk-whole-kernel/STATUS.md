# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | no | not compiled | assembly: opcode=MOV64ri; runtime-constant patch site requires captured-value binding: runtime_ptr_USER_PTR_MAX | P |
| `copy_from_kernel_nofault` | yes | rejected | pointer_provenance: Possibly NULL pointer passed to trusted arg0 | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | not compiled | binding unavailable: unassociated_update_sites, unattributed_memory_writes | SC |
| `__ebpfos_bound_apic_call_write` | no | not compiled | binding unavailable: unassociated_update_sites, unattributed_memory_writes | SC |
| `__mod_zone_page_state` | yes | rejected | pointer_provenance: # invalid mem access 'mem_or_null' | U |
| `_prb_read_valid` | yes | rejected | pointer_provenance: # pointer arithmetic on untrusted_ptr_or_null_ prohibited, null-check it first | U |
Pushed rules `d1595a861019`; verifier image `5685a9928bbe`; [scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T155817062471Z.md). Fixed selected-hub compiled/own-body/closure delta +0/+0/+0 (same image/BTF and hub population); 0 diagnostic changes. Measured hubs: _copy_from_user, copy_from_kernel_nofault, __ebpfos_bound_apic_call_read, __ebpfos_bound_apic_call_write, __mod_zone_page_state, _prb_read_valid; other rows retain their previous measurements. Full batch continues; four CPUs/4 GiB, unchanged limits.
<!-- END WK HUB BOARD -->

Last completed run: compiled **17932/20,965**; own-body admitted **3176/20,965**; closure-complete **2866/20,965**. All-eBPF boot/BusyBox untested. Delta from previous full run on the same IR/BTF/guest image: compiled +101 (101 gained/0 lost); own-body admitted +0 (0 gained/0 lost); closure-complete +0 (0 gained/0 lost). Compile gains: 95 own bodies unchecked / six rejected, all unclosed; [named delta and causes/CSVs](../../docs/history/wk-runs/wk-20261012T082200Z-completed-name-delta.md). No per-rule attribution. Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2038aa1b6991` KVM, limits unchanged. Own-body admission is this verifier’s named global-function success, even when a later callee rejects the load. Real callee bodies remain global, except compiler-kept static helpers checked in caller context. Missing bodies/bindings and checks stopped before this body are unmeasured, not caller rejections; no placeholders. Test entries are never executed.

Audit passes: 18,437 unique complete loads, 16,228 exact cached / 2,209 fresh KVM; 303 failed loads retain named global successes. Pre-report clock 12,241.0s; no isolated-rule timing claim.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 12901 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2206 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 349 | V |
| inline assembly: opcode=TRAP; typed invalid-opcode exception context and compiled Linux handler required | 305 | P |
| loop_bound: infinite loop detected at insn # | 196 | U |
| verifier_limit: The sequence of # jumps is too complex. | 183 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 143 | V |
| pointer_provenance: # invalid mem access 'scalar' | 130 | V |
| offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 111 | V |
| codegen: unimplemented opcode | 0 | U |

Last completed run’s blocking callees and extern bindings ranked by compiled functions blocked (overlapping sets): `__ebpfos_bound_apic_call_read` 12896 (unavailable body or binding, SC); `__const_udelay` 12892 (not compiled, SC); `__ebpfos_bound_apic_call_write` 12877 (unavailable body or binding, SC); `fwnode_property_read_int_array` 12867 (not compiled, SC); `ktime_get_with_offset` 12867 (not compiled, SC).

U effects/opcodes; V types; P inline assembly (effect semantics with U); SC call bindings/CALLX. Closure-complete conjoins own-body admissions over the recorded graph, including auxiliaries; open edges block it. Full cause/idiom/callee rankings and named gradient flags: `results/wk-history/wk-20261012T082200Z.tar.gz`; actual compiler/KVM payloads remain in compressed P9 records. After pushed analysis/CSV, unused raw retires; consumed compressed cache/replay inputs and comparison tables remain.

Active sole wave `wk-20261012T115821Z`: verified L1 image `5685a9928bbe` (pin `e538a77cc`), unchanged configuration/budgets; four host workers/six preparation workers, guests four CPUs/4096 MiB. Compilation joined: **18,287/20,965 originals**, plus **520/612 auxiliaries**, emit; preparation joined with **18,804 real load objects**. **13 exact verdicts reused / 18,791 fresh KVM loads scheduled**; verification is running, final admission/closure pending. Three emitted originals fail linked codegen in retained `bad_inode_rename2` (unsupported stack arguments), leaving their own bodies unmeasured ([handoff/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-verification-handoff.md)). Current uncompiled-callee source reach blocks 13027 compiled originals; overlapping top blockers: APIC read 12856; `__const_udelay` 12852; APIC write 12837; `ktime_get_with_offset` 12828; `fwnode_property_read_int_array` 12827 ([checkpoint/CSV](../../docs/history/wk-runs/wk-20261012T115821Z.md)). After the recorded missing-header build, [V’s completed scope/CSV](../../docs/history/wk-runs/wk-hubs-20261012T150408728268Z.md) loses `_copy_from_user` emission at an unbound runtime-constant patch: six-hub delta -1/0/0. Subsequent scopes are unchanged. The [retry fix/31 host controls](../../docs/history/wk-runs/wk-20261012T115821Z-hub-retry-controls.md) is active: completed current feedback supersedes historical retry work while preserving failed analyses and tool stderr. The hub board above reports completed scoped feedback; the earlier candidate transition remains separate from [matched-context comparisons/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-hub-comparison-context.md).

Candidate image `b50432c09d3a` separately measures two copy hubs at `39d6757b1407`: 2 compiled/1 own-body admitted/0 closed, matched-context delta 0/+1/0. `_copy_from_user` admits before its real `rep_movs_alternative` role helper rejects (`R1 type=scalar expected=fp`, instruction 55); nofault remains unmeasured after a capped jump-limit diagnostic ([actual receipt readback/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-copy-candidate-readback.md)). Active-guest six-hub counts remain separate in the board above.

SC image `9534c876d19e` (pin `7939ca97a`, matching libbpf, unchanged configuration/budgets) remains queued for the normal boundary ([handoff/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-fixed-memory-handoff.md)). P9 remains enabled. New prepared objects now publish atomic links to validated compressed cache blobs: [60 host controls/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-prepared-blob-publication-controls.md); the active controller stays frozen. All **18,804 prepared inputs** now share validated blobs, including the [final 1,420-object readbacks/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-prepared-input-links-final.md). Published reuse reclaims 6.72 GB of compiler inputs and 1.79 GB of prepared inputs. Latest [native retention/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-queued-native-intermediates.md) preserves consumed guest assets. One WK image tree remains; partial builds require source re-extraction from committed pins before Kbuild. Inactive GS driver copies retire [3.56 GB/CSV](../../docs/history/wk-runs/wk-20261012T115821Z-inactive-gs-driver-copies.md), retaining all images and private source edits; restore matching drivers before later Kbuild. Disk measured 84.59%; full KVM output and shared writes continue.
