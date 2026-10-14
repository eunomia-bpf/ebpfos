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

Last completed run: compiled **18444/20,965**; own-body admitted **3235/20,965**; closure-complete **2994/20,965**. All-eBPF boot/BusyBox untested. Compiler-marked native kfunc calls satisfy dependencies; native bodies receive no eBPF admission credit. BusyBox paths: **60/1,012 (5.93%) admitted with closure**; 80% target 810, gap 750. Largest path blockers (overlapping): `vma_interval_tree_augment_rotate` 847; `pcpu_next_md_free_region` 846; `pcpu_chunk_refresh_hint` 845. Recorded native imports satisfy dependencies; replacement/boot execution remains untested. Native-set callers without own-body admission (732): `dependency not compiled` 493 (P/U/V/SC (callees)); `types: LLVM ERROR: unresolved indirect call target set before BPF code generation` 121 (SC); `btf_prototype: arg## reference type('<symbol>') size cannot be determined: -#` 19 (V); `ownership: # must be referenced or trusted` 13 (U); other causes 86. Delta from previous full run on the same IR/BTF/guest image: compiled +9 (9 gained/0 lost); own-body admitted +4 (14 gained/10 lost); closure-complete +7 (15 gained/8 lost). No per-rule attribution. Admission-loss triage: 10 own-body, 8 closure (0 closure-only), 0 BusyBox closures. `offset_bounds: # unbounded memory access, make sure to bounds check any such access` 7 (V); `btf_prototype: Caller passes invalid args into func## ('<symbol>')` 2 (V); `memory_bounds: invalid access to map value, value_size=# off=# size=-#` 1 (V). Named diagnostics and owners are in the analysis CSVs; causal commits remain unisolated.

BusyBox worklist (`184705Z`): **8,639 bodies +258 open targets; 845 own-body admitted**. Missing admission: **7,775** (joint callees 5,913; SC 1,031; V 596; U 198; P 37), plus 19 provided native bodies. Recorded-graph 80% minimum: **7,227 function repairs +248 bindings**. [Complete list/cause groups and greedy proof](../../docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/analysis.md).

Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `533673dfcfd0` KVM, limits unchanged. Own-body admission is named global-function success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. Compiler recipe `9e8defc5e94d`.

Content-addressed rerun: 11956.6s before reporting/audit; load cache lookups (including recovery): 16495 hits / 747 misses. Cached logs receive the same named-body/closure audit.

Active `221458Z`: compiled **18,447/20,965 originals +531 auxiliaries**, **+3 (3 gains/0 losses)**. [Three named ABI recoveries/CSV](../../docs/history/wk-runs/wk-20261013T221458Z-compile-delta.md). Preparation joined: **17,251 ready (+9), 1,726 dependency refusals (−6), one linked ABI failure**. Verdict cache: **9,118 hits /8,133 misses**; fresh KVM batches are running. Own-body, closure and BusyBox deltas remain pending. [Preparation partition/blockers/CSV](../../docs/history/wk-runs/wk-20261013T221458Z-load-preparation.md).

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13231 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2194 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 279 | V |
| loop_bound: infinite loop detected at insn # | 187 | U |
| koperation_registration: kfunc btf_id # is not registered as a KOperation | 126 | U |
| pointer_provenance: # invalid mem access '<symbol>' | 126 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 120 | V |
| verifier_limit: The sequence of # jumps is too complex. | 105 | U |
| pointer_provenance: # invalid mem access 'mem_or_null' | 99 | V |
| inline assembly: typed CPU/context storage binding required | 27 | U |
| codegen: unimplemented opcode | 0 | U |

Callees/bindings ranked by compiled functions blocked (overlapping): `__const_udelay` 13396 (not compiled, SC); `dr_node_release` 13383 (not compiled, SC); `ktime_get_with_offset` 13382 (not compiled, SC); `fwnode_property_read_int_array` 13381 (not compiled, SC); `ktime_get_real_ts64` 13377 (not compiled, SC).

Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. [Analysis/CSV](../../docs/history/wk-runs/wk-20261013T184705Z.md); full cause/idiom/callee breakdown and named flags: `results/wk-history/wk-20261013T184705Z.tar.gz`. Compressed P9 inputs remain; unused raw retires after the analysis/CSV push.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/p-native-source-prototypes-20261013/image --native-set /workspaces/repository/.build/p-native-source-prototypes-20261013/image/native-list/linux/ebpfos_native_set.def`.
