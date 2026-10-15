# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **2/827 (0.24%)** (RT; −2) | RT two entries: **+230 to +320 ns** instrumented median difference |
| BusyBox paths | **13/1,012 (1.28%)** (RT; −4) | RT13 timed entries: median **+270 ns**, range **+30 to +1,950 ns**; maximum one sample/arm |

RT: isolated replacements, peak one, separate image/cohort; graph timings do not isolate activation cost. 135 originals admit together in sleepable context; native replacement admits an 88-body subset; full 135 stops at existing UD2 registration, joint activation open. PX2 times 73/135 across scalar/state fixtures: 59 trivial bodies within ±0.31 ns, PELT +2.19–3.44 ns, two global readers +1.25–1.56 ns (32-call medians); 62 untimed. PX2 fixtures add zero real-entry credit. [Execution/context scopes](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md), [state costs/CSVs](../../experiments/proto/sched-linked-state-cost/analysis.md).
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

Whole image completed `114931Z`: **18,147 compiled /3,697 own-body admitted /3,245 closure-complete of20,965**; image2ffcf02c2e54, frozen compilerbeb8d3f0ea2d.17,602 audited load records (8,259 exact cached/9,343 fresh); all131 missing-record retries complete, with unchanged limits/configuration. Historical pre-215e context delta−300/+423/+230 changes compiler/image/boundary; no isolated causal attribution. Its BusyBox subset is756/93/91, separate from the scoped measurement below. [Full data](../../docs/history/wk-runs/wk-20261014T114931Z.md), [recovery/CSV](../../docs/history/wk-runs/wk-20261014T114931Z-publication-recovery.md). Whole image active `143402Z`: sole PID3324154, source2896cca7973c, matching image5b663475275d and published BusyBox124019 support. Compilation/admission/closure pending; P9 stages/verdicts reuse unchanged content. [Launch/CSV](../../docs/history/wk-runs/wk-20261015T143402Z.md).

Target **kernel/sched (827 originals)**: **550 compiled / 208 own-body admitted / 75 closure-complete**; compiler `524f57e09`, image `e10c2363fe9d`; VFS core is measured separately. [Counts/classes/mechanisms](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T150941Z/analysis.md). Delta compiled/own-body/closure: +0/+2/+0. First stops: 2 newly admitted /0 advanced phase /0 regressed. Own gains/losses: trace-forwarding wrappers 0/0; boot initstub wrappers 0/0; scheduler logic and initialization 2/0. Two logic gains: `__cond_resched_rwlock_read`/`write`; zero wrapper gains. All522 fresh loads and208 typed inputs independently checked, none missing. [Audit/CSVs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T150941Z/completion.md). Common-native-image successor waits for this push; whole-image inputs stay frozen. Incremental compiler refresh `f7ca39fc6` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T161029Z/setup.md).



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

Cache bound: **190.97GB/200GB** by independent whole-cache du at16:03Z; collector continues. [Bytes/controls](../../docs/history/wk-runs/wk-cache-bound-20261015.md). Canonical IR/BTF/images stay in place. Generated units/load objects retire only after pushed analysis/CSVs; retain at most two completed full raw runs.
Active BusyBox `20261015T161059Z`: compiler `f7ca39fc6`, image `9e5b95be82c8`; compilation/own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T161059Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Initial launch stopped before compilation on retired legacy metadata; [recovery/CSV](../../docs/history/wk-runs/wk-retired-baseline-recovery-20261015.md) preserves the native preparation bytes and observed eBPF auxiliary edges. The host controller restarts after this repair is pushed; admission remains pending.
Scoped open boundary BusyBox: **823 compiled /109 own-body admitted /23 closure-complete of 1,012 (2.27% closed)**; delta +0/+3/+0, no losses. Scheduler gains: one logic body (`__update_load_avg_blocked_se`), zero trace/init wrappers. First stops: **3 newly admitted /1 advanced unresolved binding /8 regressed**; all eight missing callees are compiled and admitted, routed to P/SC real-body linkage. Original145: 0 new/0 advanced/3 regressed; original commit evidence retained. 712 exact cached/111 fresh KVM loads; 109 admitted and eight diagnostic typed inputs SHA-read, none missing. Image5b663475275d, limits unchanged; compiler/support change together. [Audit, owners and CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T142842Z-result/completion.md). Path blockers overlap: `do_no_restart_syscall`902 unchecked; `__console_unlock`/`__die_body`879 unchecked; uncompiled `__sprint_symbol` and trace iterators879 each. Target gap787.
