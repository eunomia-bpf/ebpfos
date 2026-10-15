# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **2/827 (0.24%)** (RT; −2) | RT two entries: **+230 to +320 ns** instrumented median difference |
| BusyBox paths | **13/1,012 (1.28%)** (RT; −4) | RT13 timed entries: median **+270 ns**, range **+30 to +1,950 ns**; maximum one sample/arm |

RT: isolated replacements, peak one, separate image/cohort; instrumented graph observations, not isolated activation cost. RT full135-body linked object checks132 originals; the complete842-write table exceeds256-record metadata transport before verification, zero object admission. Separate63 scalar fixture bodies execute together through test callers. Whole64-site patches cost10.57–11.21ms outside calls; PELT table recovery separately saves0.61–1.82ns in paired body medians. PX2 fixtures add zero real-entry credit; simultaneous scheduler replacement and plain direct-call activation remain open. [Execution/cost scopes](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md), [body costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/px2-scheduler-cost.md), [linked-set counts/costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/px2-linked-set.md), [latest set frontier](../../docs/history/wk-runs/wk-runtime-progress-20261015/rt-publication-progress.md).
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

Whole image, last completed historical pre-`215e` run: **18,447 compiled /3,274 own-body admitted /3,015 closure-complete of20,965**, delta+3/+39/+21; BusyBox62/1,012 closed. [Evidence/tables](../../docs/history/wk-runs/wk-20261013T221458Z.md). Historical stock/L1 pair13,964/2,922/2,711→14,227/2,947/2,728, same limits/configuration; multiple image changes. [Both arms](../../docs/history/wk-runs/wk-l1-delta-20261011T003008Z.md). Whole-image active `114931Z`: **18,147/20,965 originals compiled**, plus528 auxiliaries;17,602 load candidates; after recovery8,259 exact cached verdicts/9,343 fresh remaining. **Own-body/closure pending.** Same frozen compiler/driver resumes17,605 preparations after host metadata-reader repair;69 controls pass. [Recovery/CSV](../../docs/history/wk-runs/wk-preparation-resource-metadata-20261015.md). Compilation delta20 gains/320 losses (V283/SC37), changed compiler/image/boundary; BusyBox756 compiled. Leading source-uncompiled blocker `fwnode_get_next_parent`:7,746 originals (overlapping reach). [Delta/ranks](../../docs/history/wk-runs/wk-20261014T114931Z-compiler-delta/analysis.md). One existing full batch PID3193176; no new full batch. Guest32 memory panic leaves missing records; existing individual retry remains pending. [Serial/CSV](../../docs/history/wk-runs/wk-20261014T114931Z-guest32-memory-20261015.md).

Target **kernel/sched (827 originals)**: **548 compiled /190 own-body admitted /70 closure-complete**, delta−12/+15/−22; compiler`3737fb8a1`, typed-storage image`2ce9c4a2248f`. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T113914Z/analysis.md). Own gains/losses: **trace wrappers0/0; boot initstub1/0; scheduler logic26/12**; closures0/22, no new execution. First stops:27 newly admitted/33 advanced/32 regressed; advances27 caller-contract/5 dependency/1 per-CPU. [Audit/names/repair owners](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T113914Z/completion.md). All190 admitted and12 failed final typed inputs retained.503 fresh exact verdicts; compiler and image both change, no unique causal rule. Same-image refresh`123955Z` is active; one publication-contract compiler follow-up waits for its pushed audit/retirement. Incremental compiler refresh `efb7374cf` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T123955Z/setup.md).

Active BusyBox `20261015T124019Z`: compiler `3e3055f5f`, image `5b663475275d`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T124019Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.


Completed BusyBox `20261015T105555Z`: of the original145 regressions, **1 newly admitted /6 advanced phase /6 regressed**; {'unchanged first stop': 104, 'position changed; direction unestablished': 24, 'changed stop; direction unestablished': 4, 'regressed': 6, 'advanced phase': 6, 'newly admitted': 1}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T105555Z-result/busybox-145.md).

Scoped open boundary BusyBox: **823 compiled /91 own-body admitted /33 closure-complete of1,012 (3.26%;80% gap777)**; delta0/+6/−3. Own gains10/losses4; allfour losses are compiled-callee bindings, not unavailable bodies. Three closure-only losses retain own admission. First stops: **10 newly admitted /47 advanced /14 regressed**; advances45 map/typed-caller,1 global-call argument,1 native ABI. [All names/classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T105555Z-result/analysis.md), [audit/final typed inputs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T105555Z-result/completion.md). Same13 input hashes/limits; compiler/support changed. Top blocker `do_no_restart_syscall`855 (compiled, not checked); uncompiled trace iterators826 each (SC), overlapping source reach.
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

Uncompiled callees by compiled functions blocked (overlapping): `__const_udelay`13,398; `dr_node_release`13,385; `ktime_get_with_offset`13,384; `fwnode_property_read_int_array`13,383; `ktime_get_real_ts64`13,379 (SC). Closure needs every real compiled dependency and named subprogram admission; unavailable bodies stay dependency-not-compiled. Compressed full table/idioms: `results/wk-history/wk-20261013T221458Z.tar.gz`. P9 caches remain; generated units/objects retire only after pushed analysis/CSV. [Retirement evidence](../../docs/history/wk-runs/wk-busybox-retirement-20261015.md). Current-report retirement polling now has26 passing controls; [repair/CSV](../../docs/history/wk-runs/wk-retirement-refresh-20261015.md). Cache bound: **190.86GB/200GB** by independent whole-cache du; collector232.99→190.00GB,42.99GB freed.118 controls pass; the same frozen full run resumes after historical-pin repair. [Evidence/CSV](../../docs/history/wk-runs/wk-cache-bound-20261015.md).
