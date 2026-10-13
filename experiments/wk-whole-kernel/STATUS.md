# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | no | native | original native kfunc: _copy_from_user; caller prototype checks pending | P |
| `copy_from_kernel_nofault` | no | native | original native kfunc: copy_from_kernel_nofault; caller prototype checks pending | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | native | original native kfunc: __SCT__apic_call_read; caller prototype checks pending | SC |
| `__ebpfos_bound_apic_call_write` | no | native | original native kfunc: __SCT__apic_call_write; caller prototype checks pending | SC |
| `__mod_zone_page_state` | no | native | original native kfunc: __mod_zone_page_state; caller prototype checks pending | U |
| `_prb_read_valid` | no | native | original native kfunc: _prb_read_valid; caller prototype checks pending | U |
Pushed rules `b6e3c547e321`; verifier image `fb4facfe88af`; [scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Fixed selected-hub compiled/own-body/closure delta +0/+0/+0 (same image/BTF and hub population); 0 diagnostic changes. Measured hubs: _copy_from_user, copy_from_kernel_nofault, __ebpfos_bound_apic_call_read, __ebpfos_bound_apic_call_write, __mod_zone_page_state, _prb_read_valid; other rows retain their previous measurements. Full batch continues; four CPUs/4 GiB, unchanged limits.
<!-- END WK HUB BOARD -->

Last completed run: compiled **18309/20,965**; own-body admitted **3184/20,965**; closure-complete **2872/20,965**. All-eBPF boot/BusyBox untested. BusyBox paths: **53/1,012 (5.24%) admitted with closure**; 80% target 810, gap 757. Largest path blockers (overlapping): `vma_interval_tree_augment_rotate` 851; `_find_next_bit` 850; `pcpu_next_md_free_region` 850. Recorded native imports satisfy dependencies; replacement/boot execution remains untested. Compiler/image-context delta versus `wk-20261012T115821Z`: compiled +22 (22 gained/0 lost); own-body admitted +5 (6 gained/1 lost); closure-complete -1 (0 gained/1 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution. Sole admission/closure loss: `tk_xtime_add`, infinite loop at instruction 34 (U); [named delta/CSV](../../docs/history/wk-runs/wk-20261012T163930Z-completed-name-delta.md). Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `9534c876d19e` KVM, limits unchanged. Own-body admission is named global-function success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. Compiler recipe `6f9079d62b1a`. Last completed content-addressed rerun: 16606.4s before reporting/audit; load cache lookups (including recovery): 13 hits / 18829 misses. Cached logs receive the same named-body/closure audit. Last completed verifier cause ranks:

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13165 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2206 | SC |
| pointer_provenance: # invalid mem access 'mem_or_null' | 359 | V |
| loop_bound: infinite loop detected at insn # | 192 | U |
| verifier_limit: The sequence of # jumps is too complex. | 178 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 132 | V |
| pointer_provenance: # invalid mem access 'scalar' | 130 | V |
| offset_bounds: math between percpu_ptr_ pointer and register with unbounded min value is not allowed | 110 | V |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 102 | V |
| inline assembly: opcode=CLI; effect instruction requires its lowering: CLI | 86 | P |
| inline assembly: opcode=STI; effect instruction requires its lowering: STI | 42 | P |
| codegen: unimplemented opcode | 0 | U |

Current joined compiler source blockers (KVM pending; overlapping compiled originals): `fwnode_property_read_int_array` 12871 (not compiled, SC); `ktime_get_real_ts64` 12867 (not compiled, SC); `do_swap` 12866 (not compiled, SC); `fwnode_get_next_child_node` 12866 (not compiled, SC); `ktime_get` 12866 (not compiled, SC). Dependency not compiled: 12998 compiled originals. [Source ranks/CSV](../../docs/history/wk-runs/wk-20261012T212637Z-compiled-name-delta.md). Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. [Analysis/CSV](../../docs/history/wk-runs/wk-20261012T163930Z.md); full cause/idiom/callee breakdown and named flags: `results/wk-history/wk-20261012T163930Z.tar.gz`. Compressed P9 inputs remain; unused raw retires after the analysis/CSV push.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /var/tmp/sc-native-set-20261012/image --native-set /workspaces/repository/.build/wk-whole-kernel/native-set-120db2307.def`.

Declared native set: **180 functions** ([Entries](../../docs/native-set.md#entries)); active sole wave `wk-20261012T212637Z` uses eleven registered imports, image `fb4facfe88af`, frozen list from pin `120db2307`, matching libbpf, four CPUs/4096 MiB and unchanged limits. Compilation joined: **18,314/20,965 originals**, +5 versus `163930` (12 gains; 7 moved to native; no other losses), plus 535 auxiliary bodies. BusyBox compilation is 828/1,012; native-aware admission/closure are pending. [Named compiler projection/CSV](../../docs/history/wk-runs/wk-20261012T212637Z-compiled-name-delta.md). Queued next: checked thirty-two-import image `11d33b167c3e` (kernel `607840eab`; global scalar contracts, five IPI imports and `default_idle`), after this wave's audit; [handoff/CSV](../../docs/history/wk-runs/wk-native-global-scalar-20261013.md). Sixteen saved SC controls pass; named `apic_send_IPI_allbutself` admits in that scope. Whole-image/BusyBox gains remain pending. Active-wave retention shares published terminal subsets; future emitted/restored inputs link directly to P9. Unused raw retires after pushed analysis/CSV.

Offline cache: 200 GB bound; live collection 490.97→189.99 GB (independent `du` 192.11 GB), root free 355.65 GB. Linked/active inputs preserved; after-batch and periodic collection enabled. [Readback/CSV](../../docs/history/wk-runs/wk-cache-gc-20261013.md).

Blocker ranking now includes admitted bodies whose closure has missing callees: 27 omitted originals found in the completed baseline; headline flags unchanged. The current full run will use the corrected ranking at completion. [Repair/CSV](../../docs/history/wk-runs/wk-blocker-rank-20261013.md).
