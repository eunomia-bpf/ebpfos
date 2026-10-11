# U — effect compiler rules

Strict memory-model retry: NULL publication/reload/unchecked destination now
rejects; explicit source condition admits. **12 admit / 36 reject**, two missing
prerequisites; canonical reads and checked insertion each match **64/64** in
separate KVM guests. Canonical LRU/list, hlist and rbtree remaining failures
are reported; no guards inserted into their IR. Continuing general image-wide
field facts and construction/publication state, no operator wait.
[Control, every verdict and paired data](typed-store-nullable-destination-20261010.md).
Diagnostic private fixture is not a landed kernel rule or WK gain.

[WK](../wk-whole-kernel/STATUS.md) is the sole whole-image run. Last completed
default-compiler run `162136Z`: **13,964 compiled / 2,910 own-body admitted /
2,699 closure-complete** of 20,965; vs `132432Z` +32 compiled, +6 admitted,
+3 closed, no losses and no exclusive U attribution. All-eBPF boot/BusyBox
untested. `tk_xtime_add` now admits and is closure-complete (256/256 source
differential satisfies acceptance); SHA compilation restored (2,800
instructions) but its named body unmeasured after the entry limit; all eight
tracked bodies compile; packet callers remain blocked by bindings.
[WK completed delta/CSV](../../docs/history/wk-runs/wk-20261010T162136Z-delta.md);
[previous U follow-up and 22-row CSV](wk-132432-effects-20261010.md) retains its
older selected scope.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Exact population-count progress for finite bit-mask walks (discarded) | **0 scoped**: core `hrtimer_bases_first` moves from infinite-loop rejection to jump complexity, then the processed-instruction limit. No product rule/full run. | None; candidates rejected, not executed. O2 recreated the branch scan and lost the count's range mask. [Report/CSV](bit-iteration-20261010.md). |
| Pure guarded subtraction loops become quotient/remainder arithmetic | **1 scoped stock admission:** `tk_xtime_add`, two loops; independently checked global admits (75 processed), baseline rejects infinite loop. **1 new admission and closure-complete in completed WK `073245Z`.** Existing loop pass integration; no cap or memory contract. | **256/256** actual source outputs match separate four-vCPU native/BPF guests, complete 640-byte state and input unchanged. Four negative shapes unchanged; finite-effect regression passes. [Report/CSV](subtraction-loops-20261010.md). |
| Large constant scalar muxes become ordinary CFG choices | **0 new admissions; compilation restored in completed WK.** Restores `sha256_blocks_generic` emission in scoped replay (both linear/mask forms; 456-byte maximum stack offset). Eight folded table reads caused the regression; replacing packet/ABI/subprogram passes did not repair it. More code, no performance claim. | **256/256 original SHA outputs now match**, separate four-vCPU native/BPF guests (fixed one/two-block static callers, BTF retained; all 32 bytes). Stock controls admit at 7,211/14,287 processed instructions; independent global object still rejects at 1,000,001. WK stops at the entry limit before checking the named body. [Source control/CSV](sha-source-control-20261010.md); [repair isolation](subtraction-loops-20261010.md). |
| Preserve complete-record copy ABI before address lowering | **1 restored and closure-complete in completed WK:** `copy_irq_alloc_info`, formerly rejected at store instruction 22. Pending acceptance check now satisfied. | **512/512** actual canonical-body outputs match separate four-vCPU native/BPF guests: copy and NULL-source clearing, all 72 bytes, source unchanged. [Control](../../tests/record-copy-regression/README.md), [CSV](control-results-20261010.csv). No new write authority or memory representation. |
| Call-scoped lifetimes for compiler-owned scalar packets | **2 WK compilation restorations, 0 measured admissions:** `show_stat` / `event_trace_init_fields` emit 1,061 / 221 instructions but unresolved callee bindings stop their loads. Scoped stack **384 / 80 bytes**. `perf_event_ksymbol` and `bpf_is_state_visited` still fail stack limits; follow-ups ended. | **256/256** generic mixed-width, sequential/nested-call outputs match separate four-vCPU native/BPF KVM; old pass fails the stack limit. Original-body execution unmeasured. |
| Generic typed-pointer stores | **0 WK; rollout stopped.** Real LRU admits at 68 instructions with diagnostic source-derived views/constant fields; load-only NULL-store/reload destination also admits at 10, never executed. Temporary kernel patch removed; operator decision needed. | **64/64 real LRU topology/effects** match unchanged native IR in a separate guest. Earlier insertion/read checks remain 64/64. [42 follow-up verdicts/CSVs](typed-store-source-views-20261010.md); helpers under tests only. |
| Retire per-variable CPU arrays; keep original Linux layout | **0 new functions; blocked.** Stock rejects the whole-DATASEC producer BTF. Removed the dormant array-selection analysis; no substitute representation. | Seven host controls pass **1,436 checks**; both compiler consumers build. No end-state execution claim. [Rule/control](../../docs/idioms/per-cpu-pointers.md). |
| Existing frame-address lowering with matching L1 descriptors | **Pending WK.** Clean kernel pin `c8da94d59`, canonical configuration, image #32. Three affected core bodies compile; 104 RETURNADDR rows are candidates, not predicted admissions. | Four-vCPU KVM: two scalar observations admitted/executed; two dereferences rejected (`invalid mem access 'scalar'`). JIT contains each MOV. No source-PC differential claim. |

## Open and next WK check

- Original loop/store repairs remain committed; the [current 14-name
  checkpoint/CSV](wk-regression-checkpoint-20261010.md) finds twelve still
  admitted in completed WK and two offset-bound rejections (`init_cea_offsets`,
  `nr_processes`). Completed WK `073245Z` retains the twelve admissions/closures
  and both offset rejections. Its three new admission losses: `btf_resolve_size`
  / `calculate_node_totalpages` unmeasured after entry limits, and
  `inat_get_avx_attribute` rejected for immutable-table map bounds (V).
- CPU memory remains unresolved; arrays alter addresses. Saved IR for both
  remaining U regressions already emits all eight offset-table loads at constant
  slots, then uses the scalar CPU-area delta with a per-CPU template address;
  the unresolved obligation is original-area pointer provenance, which depends
  on the held memory-model decision. [Address extract](wk-percpu-regression-addresses-20261010.csv).
- Packet integration: scoped replay with `035509`'s recipe and rebuilt SHA
  `32997c40` emits both (384/80-byte stack); completed WK independently confirms
  **221/1,061 emitted instructions**, but unresolved `__trace_define_field` /
  `arch_irq_stat_cpu` prevent named-body verification.
  [Two-row extract](packet-wk-integration-20261010.csv).
- Parser omitted `!read_ok`; fix: 49 host tests, no admission change. Of 106
  opcode failures, 104 RETURNADDR (`opcode: 22`) lack descriptors, two also fail
  ABI. WK needs its own fresh current-pin image; U's rejected diagnostic #34
  must not be used.

## Links

- [Full round history](../../docs/history/2026-10-10-u-imports-rounds.md);
  [status detail before condense](../../docs/history/2026-10-11-u-imports-status-detail.md)
- Extracts: [control](control-results-20261010.csv), [priority](current-task-priority-20261010.csv)
- [Cleanup audit](../../results/docs-cleanup-u-completed-loss-scope-report-20261010.tar.gz); [CSV](cleanup-u-completed-loss-scope-report.csv)
