# Whole-image batch

<!-- WK REAL ENTRY -->

| Scope | Running at real entry | Per-call cost against native |
|---|---|---|
| Target kernel/sched | **6/827 (0.73%)** observed; 87 installed together | Not isolated: native111/compiled87 candidates; no matching per-call inputs |
| BusyBox paths | **6/1,012 (0.59%)** in this scheduler cohort | Not isolated: native111/compiled87 candidates; no matching per-call inputs |

Latest RT shared-object cohort: 87 entries installed together, six compiled globals observed; publication/rollback works, whole-call epoch drain remains open. P now prepares110/111 together, with zero activation/execution in that check. Native111/compiled87 arms have no matching per-call inputs, so activation overhead is unestablished. Earlier isolated cohort: two scheduler/13 BusyBox entries, instrumented median gaps +230–320/+270 ns; counts are not pooled. PX2 fixture coverage is 82/135, with 53 untimed; conditional quotient reuse saves 4.06–5.00 ns on tested equal-divisor inputs and loses 0.31 ns on zero/special inputs. PX2 fixtures add zero real-entry credit. [Execution and costs](../../docs/history/wk-runs/wk-runtime-progress-20261015/analysis.md).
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

Target **kernel/sched (827 originals)**: **551 compiled /168 own-body admitted /82 closure-complete**; delta +1/−40/+7 (13 admission gains/53 losses). Trace-forwarding wrappers0/38 gains/losses; scheduler logic and initialization13/15; boot wrappers0/0. First stops:13 new/9 advanced/87 regressed. P/V:38 wrapper argument stops; U/V:49 typed-entry/transport stops, including15 lost logic admissions. All408 fresh load receipts,168 admitted inputs and87 diagnostic inputs independently checked, none missing. Compiler/image/boundary change together; no unique causal commit. [Counts/classes/owners and CSVs](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T161029Z/completion.md). Composed-context successor waits for pushed evidence and retirement. Incremental compiler refresh `ec8368481` is pending: [setup](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T172810Z/setup.md). Queued U repair `c5c9e9a9b`: focused52 advanced/15 admitted, recovering13 lost logic admissions; newer-image totals pending. [Names/attribution](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T172810Z/input-repair.md). Compiler-only checkpoint: **551/827** (0 gains/0 losses); own-body/closure pending. [CSV](../../docs/history/wk-runs/wk-sched-compiler-refresh-20261015T172810Z/sched-compile/analysis.md).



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

Compiled functions blocked by uncompiled callees (overlapping): `fwnode_get_next_parent`8,072; `fwnode_count_parents`, `fwnode_full_name_string`, `fwnode_get_nth_parent`, `fwnode_string`8,055 each(SC). Real internal bodies and all named checks are required; unavailable dependencies receive no placeholders.

Cache bound: **192.86GB/200GB** by independent whole-cache du at17:53Z; collector continues. [Bytes/controls](../../docs/history/wk-runs/wk-cache-bound-20261015.md). [Published-build cleanup](../../docs/history/wk-runs/wk-pushed-build-cleanup-20261015T1645Z.md): 68 obsolete paths/1.38GB removed; [three more published scratch paths/11MB](../../docs/history/wk-runs/wk-pushed-scratch-retirement-20261015T1734Z.md) retired; [five more published diagnostic trees/6.85MB](../../docs/history/wk-runs/wk-pushed-diagnostic-retirement-20261015T1803Z.md) removed, with the active collector log retained. Active batches preserved. Canonical inputs stay in place; units/load objects retire after pushed analysis/CSVs; retain two completed full raw runs.
Active BusyBox `20261015T161059Z`: compiler `f7ca39fc6`, image `9e5b95be82c8`; own-body/closure pending. [Launch/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T161059Z.md). Preceding admitted eBPF support retained; configuration/limits unchanged. Initial launch stopped before compilation on retired legacy metadata; [recovery/CSV](../../docs/history/wk-runs/wk-retired-baseline-recovery-20261015.md) preserves the native preparation bytes and observed eBPF auxiliary edges. Same-input warm-callee preparation recovered1,336 compiled bodies without root recompilation;691 candidates (18 exact cached/673 fresh KVM checks), admission pending. [Recovery/inputs](../../docs/history/wk-runs/wk-busybox-warm-preparation-recovery-20261015.md). Root compilation: **760/1012**; 11 gains/74 losses. [Compile worklist/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T161059Z-compile/analysis.md). All74 compiler losses stop at unestablished Linux storage bindings; [named symbols/CSV](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T161059Z-compile/lost-storage-ranking.csv).
Completed BusyBox `20261015T161059Z`: of the original145 regressions, **9 newly admitted /22 advanced phase /36 regressed**; {'regressed': 36, 'unchanged first stop': 27, 'changed stop; direction unestablished': 49, 'advanced phase': 22, 'newly admitted': 9, 'position changed; direction unestablished': 2}. [Commit/lane follow-up](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T161059Z-result/busybox-145.md).
Scoped open boundary BusyBox: **21/1,012 (2.08%) with closure**; compiled 760, own-body 83; failures by owner: V 575; SC 164; P 118; U 72. 80% gap 789; image `9e5b95be82c8`. [Analysis/CSVs](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T161059Z-result/analysis.md). Whole-image boundary unchanged; replacement execution untested. Scoped cohort delta: compiled 823→760 (11 gained/74 lost, net -63); own_body_admitted 109→83 (24 gained/50 lost, net -26); closure_complete 23→21 (3 gained/5 lost, net -2); differing inputs, no isolated attribution. First stops: 24 newly admitted; 122 later-phase (unresolved_symbol92/btf_prototype13/native-address10/other4/btf_prototype2/argument-ABI1); 237 regressions. [Classes/positions](../../docs/history/wk-runs/wk-busybox-open-scope-20261015T161059Z-result/first-stop-classes.csv). Path blockers (overlapping): `do_no_restart_syscall` 868 (not_checked); `rep_movs_alternative` 842 (not compiled); `delta_to_ns_safe` 836 (not compiled). Uncompiled callees: `rep_movs_alternative` 842 (P/U/V/SC (callees)); `delta_to_ns_safe` 836 (P/U/V/SC (callees)); `generic_fillattr` 835 (V).
