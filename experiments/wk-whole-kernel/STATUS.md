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

Last completed whole-image run, historical pre-`215e` checker: **18,447 compiled / 3,274 own-body admitted / 3,015 closure-complete**, denominator **20,965**. Delta **+3/+39/+21** (own bodies 77 gained/38 lost; closures 48 gained/27 lost). BusyBox **62/1,012 (6.13%)** closed. Image `533673dfcfd0`, recipe `d406d0a20131`, real KVM, unchanged limits. Native bodies receive no eBPF credit; entry/replacement execution remains untested. [Full evidence/CSVs](../../docs/history/wk-runs/wk-20261013T221458Z.md).
Frozen checkpoint `025937Z`: **18,438 compiled**, net −9 (2 gains/11 U crashes; focused replay recovers eleven). Exact image retired; rebuilt bytes differ. [Checkpoint/input evidence](../../docs/history/wk-runs/wk-20261014T025937Z-input-retirement.md). Sole whole-image watcher `114931Z` remains active with baseline global preparation, per-unit native marking and real root/callee bodies. New full counts pending. [Repair/CSVs](../../docs/history/wk-runs/wk-whole-native-boundary-20261014/analysis.md).
Scoped open boundary BusyBox: **756 compiled / 93 own-body admitted / 78 closure-complete**, denominator **1,012 (7.71%)**; target 810, gap **732**. Same-root delta from `093522Z`: **−27/+1/+1**; `kernel_fpu_end` is the sole admission/closure gain, no admission losses. All 27 compile losses are V unsupported-argument ABI. Missing own-body owners: **V 572/SC 274/U 58/P 15**. Compiler `53fbc6b67`, image `a73b8f5c94b9`; 754 fresh KVM triplets and physical ELF/protocol keys audited, then ten intermediate paths retired after push. Four CPUs/4,096 MiB; limits unchanged. Changed compiler/image/boundary prevent isolated attribution; replacement execution untested. [Result/cause/owner/delta CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T112157Z-result/analysis.md).
Path blockers (overlapping): `do_no_restart_syscall` 384 and `rcu_sr_normal_gp_cleanup_work` 196 (compiled, unchecked); `__ebpfos_bound_tp_func_mmap_lock_acquire_returned` 194 (binding unavailable). **5,065 uncompiled callees**: `__traceiter_mmap_lock_acquire_returned`/`__traceiter_mmap_lock_released` 194 each (SC indirect targets); `__ebpfos_callback_43` 193 (V pointer exchange/alignment/storage). [Full uncompiled rank](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T112157Z-result/uncompiled-callees.csv).
Pending scoped BusyBox: `125904Z` uses frozen compiler `8db0e56e2`, P's 1,588-entry formatted-call boundary and image `c64c4b98d385`; preceding admitted support stays as real eBPF bodies and is reverified. Inputs match the published queue; new verdicts pending. Whole-image inputs unchanged. [Launch/input CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T125904Z.md). Root compilation: **756/1012**; 0 gains/0 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T125904Z-compile/analysis.md).
BusyBox worklist (`184705Z`): union **8,639 bodies +258 open targets**, 845 admitted; 7,775 missing (joint callees 5,913/SC 1,031/V 596/U 198/P 37), plus 19 native bodies. Recorded-graph 80% minimum: **7,227 repairs +248 bindings**. [Complete worklist/greedy analysis](../../docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/analysis.md).

Last completed full-run causes (historical pre-`215e`, ranked by normalized cause):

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

Uncompiled callees ranked by compiled functions blocked (overlapping): `__const_udelay` 13398, `dr_node_release` 13385, `ktime_get_with_offset` 13384, `fwnode_property_read_int_array` 13383, `ktime_get_real_ts64` 13379 (SC). Closure requires every real eBPF dependency, including auxiliaries, to admit; open edges block it. Compressed full tables/idiom breakdown: `results/wk-history/wk-20261013T221458Z.tar.gz`. P9 caches remain; generated units retire after analysis/CSV push.

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --publish --kernel-build .build/wk-typed-store-20261014T092314Z/image --native-set experiments/p-asm-files/native-unused-followup-20261014.def --native-preparation-set .build/wk-whole-kernel/scoped-boundary-handoff-20261014/native-preparation.def --native-boundary-data results/wk-busybox-open-scope-20261014T093522Z/candidate-definition.json.gz --native-support results/wk-busybox-open-scope-20261014T093522Z`. Baseline preparation and real support bodies remain required.
