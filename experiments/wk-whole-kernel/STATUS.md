# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | no | native | original native kfunc: _copy_from_user; caller results below | P |
| `copy_from_kernel_nofault` | no | native | original native kfunc: copy_from_kernel_nofault; caller results below | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | native | original native kfunc: __SCT__apic_call_read; caller results below | SC |
| `__ebpfos_bound_apic_call_write` | no | native | original native kfunc: __SCT__apic_call_write; caller results below | SC |
| `__mod_zone_page_state` | no | native | original native kfunc: __mod_zone_page_state; caller results below | U |
| `_prb_read_valid` | no | native | original native kfunc: _prb_read_valid; caller results below | U |
Pushed rules `b6e3c547e321`; verifier image `fb4facfe88af`; [scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Fixed selected-hub compiled/own-body/closure delta +0/+0/+0 (same image/BTF and hub population); 0 diagnostic changes. Measured hubs: _copy_from_user, copy_from_kernel_nofault, __ebpfos_bound_apic_call_read, __ebpfos_bound_apic_call_write, __mod_zone_page_state, _prb_read_valid; other rows retain their previous measurements. Full batch audited below; four CPUs/4 GiB, unchanged limits.
<!-- END WK HUB BOARD -->

Last completed run: compiled **18314/20,965**; own-body admitted **3243/20,965**; closure-complete **2905/20,965**. All-eBPF boot/BusyBox untested. Compiler-marked native kfunc calls satisfy dependencies; native bodies receive no eBPF admission credit. BusyBox paths: **55/1,012 (5.43%) admitted with closure**; 80% target 810, gap 755. Largest path blockers (overlapping): `vma_interval_tree_augment_rotate` 849; `_find_next_bit` 848; `pcpu_next_md_free_region` 848. Recorded native imports satisfy dependencies; replacement/boot execution remains untested. Compiler/image-context delta versus `wk-20261012T163930Z`: compiled +5 (12 gained/7 lost); own-body admitted +59 (87 gained/28 lost); closure-complete +33 (43 gained/10 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution.

Native-set callers without own-body admission (297): `dependency not compiled` 179 (P/U/V/SC (callees)); `types: LLVM ERROR: unresolved indirect call target set before BPF code generation` 44 (SC); `codegen: only small returns supported` 9 (V); `btf_prototype: arg## byte buffer cannot erase provenance or typed write authority` 7 (V); other causes 58.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `fb4facfe88af` KVM, limits unchanged. Own-body admission is named global-function success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. Compiler recipe `453ae0ffad59`.

Initial compile-cache population: 17408.6s before reporting/audit; load cache lookups (including recovery): 0 hits / 18845 misses. The clock precedes saved-log recovery; complete recovery latency was not measured. Cached logs receive the same named-body/closure audit. Next-run verdict keys use the complete ELF, image/BTF, loader and unchanged load limits/protocol; authority rows named by the object invalidate them. A different image requires fresh verification.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13123 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2204 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 359 | V |
| loop_bound: infinite loop detected at insn # | 197 | U |
| verifier_limit: The sequence of # jumps is too complex. | 184 | U |
| pointer_provenance: # invalid mem access 'scalar' | 141 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 121 | V |
| offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 114 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 109 | V |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 86 | P |
| inline assembly: opcode=STI; effect instruction requires its lowering: STI | 42 | P |
| codegen: unimplemented opcode | 0 | U |

Callees/bindings ranked by compiled functions blocked (overlapping): `dr_node_release` 13277 (not compiled, SC); `fwnode_property_read_int_array` 13275 (not compiled, SC); `do_swap` 13272 (not compiled, SC); `ktime_get_real_ts64` 13271 (not compiled, SC); `fwnode_get_next_child_node` 13270 (not compiled, SC).

Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. [Analysis/CSV](../../docs/history/wk-runs/wk-20261012T212637Z.md); full cause/idiom/callee breakdown and named flags: `results/wk-history/wk-20261012T212637Z.tar.gz`. Compressed P9 inputs remain; unused raw retires after the analysis/CSV push.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /var/tmp/sc-native-set-20261012/image --native-set /workspaces/repository/.build/wk-whole-kernel/native-set-120db2307.def`.

Native plan: **182 declared functions** ([Entries](../../docs/native-set.md#entries)); the completed run uses eleven registered entries, 393 marked edges and 342 original callers (45 own-body admitted, 32 closed, included above). Active sole run `wk-20261013T025513Z` keeps image `11d33b167c3e`, kernel `607840eab`, four CPUs/4096 MiB and unchanged limits; [handoff/CSV](../../docs/history/wk-runs/wk-native-global-scalar-20261013.md). Recipe `80d5401cc09f` and 34 artifacts are frozen. Prepared inventory: 20,965 originals, 637 auxiliaries; 1,162 native edges on 717 original callers. Compilation complete: **18,438 originals / 537 auxiliaries**; KVM admission/closure is pending. Next boundary: P image `55dc6d5a6721`, 116 registrations/66 preparation failures; [handoff/CSV](../../docs/history/wk-runs/wk-native-bulk-handoff-20261013.md). Later changes wait for completion.

Cache stays bounded at 190 GB with linked/active inputs protected; root free exceeds 300 GiB. [Collection/CSV](../../docs/history/wk-runs/wk-cache-gc-20261013.md). Caller [ranking/CSV](../../docs/history/wk-runs/wk-native-callers-20261013.md) and cache [controls/CSV](../../docs/history/wk-runs/wk-verdict-cache-20261013.md): 145 host controls pass; no new KVM loads or admissions.

Load-preparation [controls/CSV](../../docs/history/wk-runs/wk-load-dependencies-20261013.md): 149 host checks pass. Known uncompiled emitted callees stop preparation as unchecked dependencies; exception/native-import objects retain their existing path. The active run recorded 1,752 preparation refusals (1,672 originals / 80 auxiliaries). [Reporting recovery/CSV](../../docs/history/wk-runs/wk-archive-baseline-recovery-20261013.md): 106 host controls pass; all 34 artifacts stay frozen. KVM gain and full-run saving remain pending.
