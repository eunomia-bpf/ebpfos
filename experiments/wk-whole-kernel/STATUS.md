# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **2/827 (0.24%)** (RT; −2) | RT two entries: **+230 to +320 ns** instrumented median difference |
| BusyBox paths | **13/1,012 (1.28%)** (RT; −4) | RT13 timed entries: median **+270 ns**, range **+30 to +1,950 ns**; maximum one sample/arm |

RT: isolated replacements, peak one, separate image/cohort; instrumented graph observations, not isolated activation cost. RT now admits all135 selected originals and14 support globals in one linked object with842 write records; joint activation and whole-set costs remain unmeasured. Separate63 scalar fixture bodies execute together through test callers. Whole64-site patches cost10.57–11.21ms outside calls; PELT table recovery separately saves0.61–1.82ns in paired body medians. PX2 fixtures add zero real-entry credit; simultaneous scheduler replacement and plain direct-call activation remain open. [Execution/cost scopes](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md), [body costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/px2-scheduler-cost.md), [linked-set counts/costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/px2-linked-set.md), [latest set frontier](../../experiments/rt-live/reemit-analysis.md).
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

Last completed run: compiled **18147/20,965**; own-body admitted **3697/20,965**; closure-complete **3245/20,965**. All-eBPF boot/BusyBox untested. Compiler-marked native kfunc calls satisfy dependencies; native bodies receive no eBPF admission credit. BusyBox paths: **91/1,012 (8.99%) admitted with closure**; 80% target 810, gap 719. Largest path blockers (overlapping): `bpf_iter_num_next` 144; `__ebpfos_direct_varargs_sprintf` 142; `__sprint_symbol` 142. Recorded native imports satisfy dependencies; replacement/boot execution remains untested.

BusyBox worklist (`184705Z`): **8,639 bodies +258 open targets; 845 own-body admitted**. Missing admission: **7,775** (P/U/V/SC (callees) 5,913; SC 1,031; V 596; U 198; P 37), plus 19 provided native bodies. Recorded-graph 80% minimum: **7,227 function repairs +248 bindings**. [Complete list/cause groups and greedy proof](../../docs/history/wk-runs/wk-20261013T184705Z-busybox-worklist/analysis.md).

Native-set callers without own-body admission (7954): `dependency not compiled` 3691 (P/U/V/SC (callees)); `types: LLVM ERROR: unresolved indirect call target set before BPF code generation` 1035 (SC); `btf_prototype: native argument pointee must be scalar or a scalar-only struct` 531 (V); `other: # type=map_value expected=ptr_, trusted_ptr_, rcu_ptr_` 369 (V); other causes 2328. Compiler/image-context delta versus `wk-20261013T221458Z`: compiled -300 (20 gained/320 lost); own-body admitted +423 (618 gained/195 lost); closure-complete +230 (325 gained/95 lost). Canonical IR/source BTF match; verifier context changed. No isolated compiler-rule or kernel-effect attribution. Admission-loss triage: 195 own-body, 95 closure (12 closure-only), 3 BusyBox closures. `memory_bounds: invalid access to memory, mem_size=# off=# size=#` 31 (V); `no_diagnostic` 23 (V); `btf_prototype: Caller passes invalid args into func## ('<symbol>')` 21 (V). Named diagnostics and owners are in the analysis CSVs; causal commits remain unisolated. Canonical LLVM 18.1.3 IR; Linux L1 verifier, image SHA256 `2ffcf02c2e54` KVM, limits unchanged. Own-body admission is named global-function success, including failed loads. Callees use real global bodies; compiler-kept static helpers are checked in caller context. Missing dependencies or checks stopped before a body remain unmeasured; no placeholders or entry execution. Compiler recipe `beb8d3f0ea2d`. Initial compile-cache population: 95280.7s before reporting/audit; load cache lookups (including recovery): 8712 hits / 26492 misses. Cached logs receive the same named-body/closure audit.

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

Callees/bindings ranked by compiled functions blocked (overlapping): `fwnode_get_next_parent` 8072 (not compiled, SC); `fwnode_count_parents` 8055 (not compiled, SC); `fwnode_full_name_string` 8055 (not compiled, SC); `fwnode_get_nth_parent` 8055 (not compiled, SC); `fwnode_string` 8055 (not compiled, SC). Unresolved extern bindings to compiled functions (SC): `strlen` 1. Closure requires every recorded eBPF dependency, including auxiliaries, to admit; open edges block it. [Analysis/CSV](../../docs/history/wk-runs/wk-20261014T114931Z.md); full cause/idiom/callee breakdown and named flags: `results/wk-history/wk-20261014T114931Z.tar.gz`. Compressed P9 inputs remain; unused raw retires after the analysis/CSV push. Rerun: `python3 experiments/wk-whole-kernel/run.py --watch --kernel-build /workspaces/repository/.build/wk-typed-store-20261014T092314Z/image --native-set /workspaces/repository/experiments/p-asm-files/native-unused-followup-20261014.def`.

Active BusyBox `20261015T142842Z`: compiler `d07973e94`, image `5b663475275d`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T142842Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged.

Completed BusyBox `20261015T124019Z`: of the original145 regressions, **2 newly admitted /7 advanced phase /0 regressed**; {'newly admitted': 2, 'unchanged first stop': 121, 'changed stop; direction unestablished': 3, 'advanced phase': 7, 'position changed; direction unestablished': 12}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T124019Z-result/busybox-145.md).

Target **kernel/sched (827 originals)**: **548 compiled / 205 own-body admitted / 75 closure-complete**; compiler `bb86a7e9b`, image `2ce9c4a2248f`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T134004Z/analysis.md). Delta compiled/own-body/closure: +0/+7/+5. First stops: 7 newly admitted /8 advanced phase /1 regressed. Own gains/losses: trace-forwarding wrappers 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 7/0. Incremental compiler refresh `8155ac68d` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T142559Z/setup.md).

Scoped open boundary BusyBox: **823 compiled /106 own-body admitted /23 closure-complete of1,012 (2.27%;80% gap787)**; delta0/+15/−10, own gains18/losses3. Losses: global-call arguments(V), missing admitted callee binding(P/SC), nullable dereference(V); eight closure-only losses retain own admission and event obligations. First stops: **18 newly admitted /48 advanced /7 regressed**; advances37 entry trust/5 fixed-memory authority/4 global arguments/2 call bindings. [Names/classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T124019Z-result/analysis.md), [audit/final inputs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T124019Z-result/completion.md). Same13 input hashes/limits; compiler/support changed.403 exact cached/420 fresh. Top path blocker `do_no_restart_syscall`896 (compiled, not checked); uncompiled trace iterators872 each (SC), overlapping reach.

Cache bound: **191.14GB/200GB** by independent whole-cache du at14:00Z; continuing collector remains bounded. [Counts/controls](../../docs/history/wk-runs/wk-cache-bound-20261015.md).
