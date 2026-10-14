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

Last completed run: compiled **18447/20,965**; own-body admitted **3274/20,965**; closure-complete **3015/20,965**. All-eBPF boot/BusyBox untested. Compiler-marked native kfunc calls satisfy dependencies; native bodies receive no eBPF admission credit. BusyBox paths: **62/1,012 (6.13%) admitted with closure**; 80% target 810, gap 748. Largest path blockers (overlapping): `vma_interval_tree_augment_rotate` 847; `pcpu_chunk_refresh_hint` 845; `__anon_vma_interval_tree_augment_rotate` 844. Recorded native imports satisfy dependencies; replacement/boot execution remains untested. Native-set callers without own-body admission (732): `dependency not compiled` 493 (P/U/V/SC (callees)); `types: LLVM ERROR: unresolved indirect call target set before BPF code generation` 121 (SC); `btf_prototype: arg## reference type('<symbol>') size cannot be determined: -#` 19 (V); `ownership: # must be referenced or trusted` 13 (U); other causes 86. Delta from previous full run on the same IR/BTF/guest image: compiled +3 (3 gained/0 lost); own-body admitted +39 (77 gained/38 lost); closure-complete +21 (48 gained/27 lost). No per-rule attribution. Admission-loss triage: 38 own-body, 27 closure (1 closure-only), 0 BusyBox closures. `verifier_limit: The sequence of # jumps is too complex.` 9 (U); `pointer_provenance: # invalid mem access 'mem_or_null'` 7 (V); `loop_bound: infinite loop detected at insn #` 5 (U). Named diagnostics and owners are in the analysis CSVs; causal commits remain unisolated. Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `533673dfcfd0` KVM, limits unchanged. Own-body admission is named global-function success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. Compiler recipe `d406d0a20131`. Content-addressed rerun: 16563.2s before reporting/audit; load cache lookups (including recovery): 9118 hits / 8133 misses. Cached logs receive the same named-body/closure audit.

Pending whole-image compilation: `025937Z` **18,438/20,965**, delta −9 (2 gained/11 lost); all losses share a U finite-memory-loop edge-splitting host crash, including six previously closed bodies; zero BusyBox root compilation losses. KVM admission/closure pending. [Named triage/CSV](../../docs/history/wk-runs/wk-20261014T025937Z-compiler-regressions.md). U focused replay at `cf98aeed6` recovers compilation of all eleven losses; new own-body/closure verdicts and containing full-run acceptance remain pending. [Recovery CSV](../../docs/history/wk-runs/wk-20261014T025937Z-u-compiler-recoveries.csv). Selected image retired at 05:39; batch stopped before KVM; inline bitcode recovered exactly; scalar-archive relink also differs in image/ELF hashes, resume watcher awaits the exact originals. [Failure/CSV](../../docs/history/wk-runs/wk-20261014T025937Z-input-retirement.md).
Scoped open boundary BusyBox: **76/1,012 (7.51%) with closure**; compiled 757, own-body 91; failures by owner: V 502; SC 349; U 55; P 15. 80% gap 734; image `2922b6f3174a`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scoped-20261014-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Cohort closure delta versus `221458Z`: +14 (16 gained/2 lost); differing compiler/image/boundary, no isolated attribution. Diagnostic readback: 86 former unknowns become V call-contract failures (85 scalar-pointee/1 non-NULL buffer); counts unchanged.
Pending scoped BusyBox: 1,012-root rerun on P image `e70313e3d79c`, compiler `e88632190`; root compilation 740 (3 gained/20 source-ABI losses, net −17 versus 757); own-body/closure pending. Prepared partial KVM cohort: **78/467 own bodies**, 4 gained/3 lost versus the same earlier scoped roots; closure unmeasured, 256 prior receipts reused. [Partial analysis/CSVs](../../docs/history/wk-runs/wk-busybox-prepared-20261014T090400Z/analysis.md). [Compile CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T065004Z-compiler-checkpoint.md). Same configuration/limits; P ABI-regression image `1442fe9194dc` queued after this result is pushed (17/20 host compilation recoveries; admission pending). [Queue/CSV](../../docs/history/wk-runs/wk-busybox-open-native-followup-20261014-queued.md). Whole-image inputs unchanged. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T065004Z.md).
BusyBox worklist (`184705Z`): **8,639 bodies +258 open targets; 845 own-body admitted**. Missing admission: **7,775** (joint callees 5,913; SC 1,031; V 596; U 198; P 37), plus 19 provided native bodies. Recorded-graph 80% minimum: **7,227 function repairs +248 bindings**. [Complete list/cause groups and greedy proof](../../docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/analysis.md).

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 13233 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2194 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 286 | V |
| loop_bound: infinite loop detected at insn # | 191 | U |
| koperation_registration: kfunc btf_id # is not registered as a KOperation | 126 | U |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 124 | V |
| pointer_provenance: # invalid mem access 'mem_or_null' | 123 | V |
| verifier_limit: The sequence of # jumps is too complex. | 117 | U |
| pointer_provenance: # invalid mem access '<symbol>' | 115 | V |
| inline assembly: typed CPU/context storage binding required | 27 | U |
| codegen: unimplemented opcode | 0 | U |

Callees/bindings ranked by compiled functions blocked (overlapping): `__const_udelay` 13398 (not compiled, SC); `dr_node_release` 13385 (not compiled, SC); `ktime_get_with_offset` 13384 (not compiled, SC); `fwnode_property_read_int_array` 13383 (not compiled, SC); `ktime_get_real_ts64` 13379 (not compiled, SC).

Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. [Analysis/CSV](../../docs/history/wk-runs/wk-20261013T221458Z.md); full cause/idiom/callee breakdown and named flags: `results/wk-history/wk-20261013T221458Z.tar.gz`. Compressed P9 inputs remain; unused raw retires after the analysis/CSV push.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/p-native-source-prototypes-20261013/image --native-set /workspaces/repository/.build/p-native-source-prototypes-20261013/image/native-list/linux/ebpfos_native_set.def`.
