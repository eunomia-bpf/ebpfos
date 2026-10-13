# Whole-image batch

<!-- WK HUB BOARD -->
| Hub | Compiled | Own body | Current blocking reason | Owner |
|---|---|---|---|---|
| `_copy_from_user` | no | native | original native kfunc: _copy_from_user; callers are separate verification units | P |
| `copy_from_kernel_nofault` | no | native | original native kfunc: copy_from_kernel_nofault; callers are separate verification units | V (U storage) |
| `__ebpfos_bound_apic_call_read` | no | native | original native kfunc: __SCT__apic_call_read; callers are separate verification units | SC |
| `__ebpfos_bound_apic_call_write` | no | native | original native kfunc: __SCT__apic_call_write; callers are separate verification units | SC |
| `__mod_zone_page_state` | no | native | original native kfunc: __mod_zone_page_state; callers are separate verification units | U |
| `_prb_read_valid` | no | native | original native kfunc: _prb_read_valid; callers are separate verification units | U |
Six scoped native hub bodies in image `fb4facfe88af` retain a fixed compiled/own-body/closure delta +0/+0/+0. [Scoped evidence/CSV](../../docs/history/wk-runs/wk-hubs-20261012T230151772514Z.md). Caller admission and full-run totals are reported separately below.
<!-- END WK HUB BOARD -->

Last completed run: compiled **18435/20,965**; own-body admitted **3231/20,965**; closure-complete **2987/20,965**. All-eBPF boot/BusyBox untested. Compiler-marked native kfunc calls satisfy dependencies; native bodies receive no eBPF admission credit. BusyBox paths: **60/1,012 (5.93%) admitted with closure**; 80% target 810, gap 750. Largest path blockers (overlapping): `vma_interval_tree_augment_rotate` 847; `pcpu_next_md_free_region` 846; `pcpu_chunk_refresh_hint` 845. Recorded native imports satisfy dependencies; replacement/boot execution remains untested. Native-set callers without own-body admission (732): `dependency not compiled` 491 (P/U/V/SC (callees)); `types: LLVM ERROR: unresolved indirect call target set before BPF code generation` 121 (SC); `btf_prototype: arg## reference type('<symbol>') size cannot be determined: -#` 19 (V); `ownership: # must be referenced or trusted` 13 (U); other causes 88. Delta from previous full run on the same IR/BTF/guest image: compiled +5 (13 gained/8 lost); own-body admitted +46 (82 gained/36 lost); closure-complete +63 (86 gained/23 lost). No per-rule attribution. Admission-loss triage: 36 own-body, 23 closure (2 closure-only), 1 BusyBox closures. `dependency not compiled` 18 (P/U/V/SC (callees)); `pointer_provenance: Possibly NULL pointer passed to trusted arg0` 4 (V); `koperation_registration: kfunc btf_id # is not registered as a KOperation` 3 (U). [Corrected named losses and lane routing](../../docs/history/wk-runs/wk-20261013T140427Z-loss-routing.md) retain every diagnostic; `tnum_sbin` has a U producer and landed metadata repair, with next-run admission pending. Causal introduction commits remain unisolated.

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `533673dfcfd0` KVM, limits unchanged. Own-body admission is named global-function success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. Compiler recipe `0bed8ae61954`.

Initial compile-cache population: 16410.4s before reporting/audit; load cache lookups (including recovery): 0 hits / 17227 misses. Cached logs receive the same named-body/closure audit. Active `184705Z` keeps image/BTF/loader: **16,495 verdict-cache hits /747 misses** from **17,242 ready loads (+15)**; **1,732 dependency refusals (−6)** and one linked ABI failure. Only misses need fresh KVM; whole-run admission/closure audit remains pending. [Preparation/CSV](../../docs/history/wk-runs/wk-20261013T184705Z-load-preparation.md). Active `184705Z`: joined compilation **18,444/20,965 originals +531 auxiliaries**, **+9 (9 gains/0 losses)**. The seven DWARF cases, `msr_init` and `check_fastcall_stack_contract` now emit; fresh KVM verification is running. [Named changes/CSV](../../docs/history/wk-runs/wk-20261013T184705Z-compile-delta.md). [Adoption/CSV](../../docs/history/wk-runs/wk-20261013T184705Z-callback-metadata-adoption.md). Admission recovery remains pending KVM. [Cache census/CSV](../../docs/history/wk-runs/wk-20261013T140427Z-cache-context.csv).

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13228 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2195 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 277 | V |
| loop_bound: infinite loop detected at insn # | 192 | U |
| koperation_registration: kfunc btf_id # is not registered as a KOperation | 126 | U |
| pointer_provenance: # invalid mem access '<symbol>' | 126 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 123 | V |
| verifier_limit: The sequence of # jumps is too complex. | 110 | U |
| pointer_provenance: # pointer arithmetic on mem_or_null prohibited, null-check it first | 99 | V |
| inline assembly: typed CPU/context storage binding required | 27 | U |
| codegen: unimplemented opcode | 0 | U |

Callees/bindings ranked by compiled functions blocked (overlapping): `__const_udelay` 13393 (not compiled, SC); `dr_node_release` 13380 (not compiled, SC); `ktime_get_with_offset` 13379 (not compiled, SC); `fwnode_property_read_int_array` 13378 (not compiled, SC); `ktime_get_real_ts64` 13374 (not compiled, SC).

Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. [Analysis/CSV](../../docs/history/wk-runs/wk-20261013T140427Z.md); full cause/idiom/callee breakdown and named flags: `results/wk-history/wk-20261013T140427Z.tar.gz`. Compressed P9 inputs remain; unused raw retires after the analysis/CSV push.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/p-native-source-prototypes-20261013/image --native-set /workspaces/repository/.build/p-native-source-prototypes-20261013/image/native-list/linux/ebpfos_native_set.def`.
