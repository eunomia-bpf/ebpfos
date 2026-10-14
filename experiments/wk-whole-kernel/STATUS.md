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

Last completed whole-image run, historical pre-`215e` checker: **18,447 compiled / 3,274 own-body admitted / 3,015 closure-complete**, denominator **20,965**. Delta from preceding full run: **+3 / +39 / +21** (own bodies 77 gained/38 lost; closures 48 gained/27 lost). BusyBox **62/1,012 (6.13%)** closed; target 810, gap 748. Image `533673dfcfd0`, compiler recipe `d406d0a20131`, real KVM, unchanged limits. Native edges satisfy dependencies; native bodies receive no eBPF credit. Entries/replacement workload unexecuted. [Full evidence and named losses](../../docs/history/wk-runs/wk-20261013T221458Z.md).

Frozen whole-image checkpoint `025937Z`: **18,438/20,965 compiled**, net −9 (2 gains/11 U edge-splitting crashes). U focused replay recovers all eleven; containing admission/closure pending. Its exact image was retired; rebuilding did not reproduce the bytes. [Checkpoint/recovery CSV](../../docs/history/wk-runs/wk-20261014T025937Z-compiler-regressions.md), [input failure](../../docs/history/wk-runs/wk-20261014T025937Z-input-retirement.md). Whole-image attempts `112148Z`/`112725Z`/`112801Z` stop before unit compilation/KVM: global native marking rejects `__dequeue_signal`’s source/image ABI. Repaired sole watcher `114931Z` uses baseline global preparation and the open list per unit; real root preserved, original ABI refusal retained, 94 host checks pass. New whole-image counts pending. [Repair/CSV](../../docs/history/wk-runs/wk-whole-native-boundary-20261014/analysis.md). Its old idle watcher exited; frozen data stays retained. [Handoff/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T093522Z-result/whole-image-handoff.md).
Active scoped rerun `112157Z`: compiler `53fbc6b67`, P source-frontier boundary, checked image `a73b8f5c94b9` (1,563 IDs; valid/invalid controls 0/−22; four CPUs/4,096 MiB, unchanged limits). **756/1,012 root bodies compile** (0 gains/27 V unsupported-argument-ABI losses); 256 uncompiled roots: **SC 126/V 110/P 15/U 5**. Admission/closure pending; [physical readback](../../docs/history/wk-runs/wk-scoped-physical-readback-20261014.md) now publishes before object retirement. [Complete compile worklist/cause/owner/loss CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T112157Z-compile/analysis.md). It started after the preceding scoped result was pushed and intermediates retired. [Launch/input CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T112157Z.md). Whole-image boundary remains the preceding scope’s measured boundary.
Scoped open boundary BusyBox `093522Z`: **783 compiled / 92 own-body admitted / 77 closure-complete**, denominator **1,012**; **7.61%**, target gap 733. Same-root delta **+43 / 0 / 0**, with 43 compile gains and no flag losses. Missing-own-body owners: **V 499; SC 350; U 56; P 15**. Strict image `2ffcf02c2e54`, compiler `9f631f46a`; 781 audited triplets (256 reused/525 fresh), all physical object/protocol keys match. Changed compiler/image/boundary prevent isolated attribution. [Analysis/cause/owner/blocker CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T093522Z-result/analysis.md), [object audit](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T093522Z-result/object-audit.md). Replacement execution untested. Path blockers (overlapping): `do_no_restart_syscall` 380 (compiled, unchecked); `__ebpfos_bound_tp_func_mmap_lock_released` 188 (binding unavailable); `__probestub_mmap_lock_released` 188 (compiled, unchecked). [Uncompiled-callee rank](../../docs/history/wk-runs/wk-busybox-open-scope-20261014T093522Z-result/blocker-frontier.md).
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

Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --publish --kernel-build .build/wk-typed-store-20261014T092314Z/image --native-set experiments/p-asm-files/native-unused-followup-20261014.def --native-preparation-set .build/wk-whole-kernel/scoped-boundary-handoff-20261014/native-preparation.def --native-boundary-data results/wk-busybox-open-scope-20261014T093522Z/candidate-definition.json.gz --native-support results/wk-busybox-open-scope-20261014T093522Z`. Baseline preparation and real support bodies remain required.
