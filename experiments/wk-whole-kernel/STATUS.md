# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **2/827 (0.24%)** (RT; −2) | RT two entries: **+230 to +320 ns** instrumented median difference |
| BusyBox paths | **13/1,012 (1.28%)** (RT; −4) | RT13 timed entries: median **+270 ns**, range **+30 to +1,950 ns**; maximum one sample/arm |

RT: isolated replacements, peak one, separate image/cohort; graph timings do not isolate activation cost.135 originals admit together in sleepable context; native replacement admits an88-body subset, with full135 blocked at existing UD2 registration and joint activation open. PX2 times63 exports:59 trivial bodies within±0.31ns, PELT+2.19–3.44ns (32-call medians);72 untimed. PX2 fixtures add zero real-entry credit. [Execution/context scopes](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md), [complete-object costs/CSV](../../docs/history/wk-runs/wk-runtime-progress-20261015/px2-complete-object-cost.md).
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

Whole image completed `114931Z`: **18,147 compiled /3,697 own-body admitted /3,245 closure-complete of20,965**; image2ffcf02c2e54, frozen compilerbeb8d3f0ea2d.17,602 audited load records (8,259 exact cached/9,343 fresh); all131 missing-record retries complete, with unchanged limits/configuration. Historical pre-215e context delta−300/+423/+230 changes compiler/image/boundary; no isolated causal attribution. Its BusyBox subset is756/93/91, separate from the scoped measurement below. [Full data](../../docs/history/wk-runs/wk-20261014T114931Z.md), [recovery/CSV](../../docs/history/wk-runs/wk-20261014T114931Z-publication-recovery.md).

Whole image active `143402Z`: sole PID3324154, source2896cca7973c, matching image5b663475275d and published BusyBox124019 support. Compilation/admission/closure pending; P9 stages/verdicts reuse unchanged content. [Launch/CSV](../../docs/history/wk-runs/wk-20261015T143402Z.md).

Target **kernel/sched (827 originals)**: **550 compiled /206 own-body admitted /75 closure-complete**; delta+2/+1/+0, no losses. Own gain `__pick_last_entity` is scheduler logic; trace/init wrappers0. First stops1 newly admitted/2 advanced kernel-global binding/0 regressed.499 exact cached/23 fresh loads. [Classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T142559Z/analysis.md), [independent audit/206 inputs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T142559Z/completion.md). Compiler524f57e09 is active on storage-alias imagee10c2363fe9d; the matching5,895-ID common native image queues after current scoped runs. [Handoff/CSV](../../docs/history/wk-runs/wk-common-native-handoff-20261015T1530Z.md). [Setup/CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T150941Z/setup.md).

Scoped open boundary BusyBox: **823 compiled /106 own-body admitted /23 closure-complete of1,012 (2.27%;80% gap787)**; delta0/+15/−10, own gains18/losses3. Losses: global arguments(V), binding to admitted callee(P/SC), nullable dereference(V);8 closure-only losses retain own admission/event obligations. First stops **18 newly admitted /48 advanced /7 regressed**; advances37 entry trust/5 fixed-memory authority/4 global arguments/2 bindings.403 cached/420 fresh; same13 external hashes/limits, changed compiler/support. [All data](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T124019Z-result/analysis.md), [audit/inputs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T124019Z-result/completion.md).

Completed BusyBox `124019Z`: original145 regressions:2 newly admitted/7 advanced/0 regressed,6 currently own-admitted; original commit/lane evidence retained. [Every attribution](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T124019Z-result/busybox-145.md). Next refresh142842Z is active.

Cause-only ranking, completed full run; idioms remain breakdowns in the linked data.

| Normalized cause | Functions | Owner |
|---|---:|---|
| dependency not compiled | 9503 | P/U/V/SC (callees) |
| types: LLVM ERROR: unresolved indirect call target set before BPF code generation | 2125 | SC |
| pointer_provenance: # invalid mem access 'scalar' | 769 | V |
| btf_prototype: native argument pointee must be scalar or a scalar-only struct | 531 | V |
| other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_ | 375 | V |
| btf_prototype: arg## reference type('<symbol>') size cannot be determined: -# | 280 | V |
| native-boundary: source ABI differs from matching-image FUNC_PROTO | 266 | P |
| lock_state: libbpf: extern (func ksym) '<symbol>': not found in kernel or module BTFs | 264 | U |
| other: # type=scalar expected=fp | 239 | V |
| inline assembly: typed CPU/context storage binding required | 27 | U |
| codegen: unimplemented opcode | 0 | U |

Compiled functions blocked by uncompiled callees (overlapping): `fwnode_get_next_parent`8,072; `fwnode_count_parents`, `fwnode_full_name_string`, `fwnode_get_nth_parent`, `fwnode_string`8,055 each(SC). Scoped BusyBox: `do_no_restart_syscall`896 compiled-but-unchecked; uncompiled trace iterators872 each. Real internal bodies and all named checks are required; unavailable dependencies receive no placeholders.

Cache bound: **190.90GB/200GB** by independent whole-cache du at15:43Z; collector continues. [Bytes/controls](../../docs/history/wk-runs/wk-cache-bound-20261015.md). Canonical IR/BTF/images stay in place. Generated units/load objects retire only after pushed analysis/CSVs; retain at most two completed full raw runs.
