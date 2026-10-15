# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **2/827 (0.24%)** (RT; −2) | RT two entries: **+230 to +320 ns** instrumented median difference |
| BusyBox paths | **13/1,012 (1.28%)** (RT; −4) | RT13 timed entries: median **+270 ns**, range **+30 to +1,950 ns**; maximum one sample/arm |

RT: isolated replacements, peak one, separate image/cohort; instrumented graph observations, not isolated activation cost. PX2 full135-body linked object refuses its typed caller contract;63 scalar fixture bodies execute together through test callers. Whole64-site patches cost10.57–11.21ms outside calls; PELT table recovery separately saves0.61–1.82ns in paired body medians. PX2 fixtures add zero real-entry credit; simultaneous scheduler replacement and plain direct-call activation remain open. [Execution/cost scopes](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md), [body costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/px2-scheduler-cost.md), [linked-set counts/costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/px2-linked-set.md).
<!-- END WK REAL ENTRY -->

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

Whole image, last completed historical pre-`215e` run: **18,447 compiled /3,274 own-body admitted /3,015 closure-complete of20,965**, delta+3/+39/+21; BusyBox62/1,012 closed. [Evidence/tables](../../docs/history/wk-runs/wk-20261013T221458Z.md). Historical stock/L1 pair13,964/2,922/2,711→14,227/2,947/2,728, same limits/configuration; multiple image changes. [Both arms](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md). Whole-image active `114931Z`: **18,147/20,965 originals compiled**, plus528 auxiliaries;17,602 load candidates; after recovery8,259 exact cached verdicts/9,343 fresh remaining. **Own-body/closure pending.** Same frozen compiler/driver resumes17,605 preparations after host metadata-reader repair;69 controls pass. [Recovery/CSV](../../docs/history/wk-runs/wk-preparation-resource-metadata-20261015.md). Compilation delta20 gains/320 losses (V283/SC37), changed compiler/image/boundary; BusyBox756 compiled. Leading source-uncompiled blocker `fwnode_get_next_parent`:7,746 originals (overlapping reach). [Delta/ranks](../../docs/history/wk-runs/wk-20261014T114931Z-compiler-delta/analysis.md). One existing full batch PID3193176; no new full batch.

Target **kernel/sched (827 originals)**: **560 compiled / 175 own-body admitted / 92 closure-complete**; compiler `71713b575`, image `c431e6a202d5`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T103846Z/analysis.md). Delta compiled/own-body/closure: +0/+40/+1. First stops: 40 newly admitted /1 advanced phase /0 regressed. [Gains by kind](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T103846Z/admission-gains-by-kind.csv): **trace wrappers +38 own/+0 closure; scheduler logic +2 own/+1 closure**, no losses or new execution.416 exact cached/113 fresh verdicts; all175 typed inputs retained. [Audit/names](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T103846Z/completion.md). One typed-storage-image follow-up queued after push/retirement. Incremental compiler refresh `3737fb8a1` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T113914Z/setup.md). Compiler-only checkpoint: **548/827** (0 gains/12 losses); own-body/closure pending. [CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T113914Z/sched-compile/analysis.md).

Active BusyBox `20261015T105555Z`: compiler`02e3cac51`, image`5b663475275d`; own-body/closure pending, same limits/configuration and real admitted support. [Setup/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T105555Z.md). Root compilation: **823/1012**; 0 gains/0 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T105555Z-compile/analysis.md).

Scoped open boundary BusyBox: **823 compiled /85 own-body admitted /36 closure-complete of1,012 (3.56%;80% gap774)**; delta+2/−13/−50. Thirteen external input hashes unchanged; compiler/support/preparation changes, no isolated attribution. First stops: **13 newly admitted /54 advanced phase /165 regressed**; advances43 typed-prototype/7 no-diagnostic/4 native-ABI. [All names/classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T085237Z-result/analysis.md). Own losses20 compiled-callee bindings/6 typed-memory;35 closure-only event losses. [Audit/final typed inputs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T085237Z-result/completion.md). Top blockers: `do_no_restart_syscall`841 (compiled, not checked); mmap-lock returned/released bindings805 each. Top uncompiled callees: mmap-lock returned/released/start trace iterators805 each (SC); overlapping source reach.

Completed BusyBox `085237Z`, original145 regressions: **6 newly admitted /41 advanced phase /4 regressed**;55 changed-cause and19 changed-position with direction unestablished,20 unchanged. [Commit/lane attribution](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T085237Z-result/busybox-145.md).

Last completed full-run causes, historical pre-`215e`, ranked by normalized cause alone; [required zero rows/CSV](../../docs/history/wk-runs/wk-required-cause-csv-20261014.md). Idioms are breakdowns only.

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

Uncompiled callees by compiled functions blocked (overlapping): `__const_udelay`13,398; `dr_node_release`13,385; `ktime_get_with_offset`13,384; `fwnode_property_read_int_array`13,383; `ktime_get_real_ts64`13,379 (SC). Closure needs every real compiled dependency and named subprogram admission; unavailable bodies stay dependency-not-compiled. Compressed full table/idioms: `results/wk-history/wk-20261013T221458Z.tar.gz`. P9 caches remain; generated units/objects retire only after pushed analysis/CSV. [Retirement evidence](../../docs/history/wk-runs/wk-busybox-retirement-20261015.md).

Cache bound: **192.43GB/200GB** by independent whole-cache du; collector232.99→190.00GB,42.99GB freed.118 controls pass; the same frozen full run resumes after historical-pin repair. [Evidence/CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md).
