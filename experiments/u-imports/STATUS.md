# U — effect rules, 2026-10-09

Completed canonical WK `181325Z`: **13,893 compiled / 2,809 own-body admitted /
2,584 closure-complete** of 20,965. Concurrent delta **+75 admitted / +47
closure-complete**, without exclusive U attribution. All original **14 U
regression bodies are restored**. All-eBPF boot/BusyBox remains untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Existing closed record/link writer, core `init_rt_rq` (no new rule) | Recorded WK store rejection → **one targeted canonical-stock named admission / complete load**, 1,664-byte writable argument; **full WK delta pending** | **Incomplete**: separate native KVM completed 4,096 cases; matching L1 admitted the eBPF body, but the runner requested the wrong BTF name before execution (**zero eBPF cases**). 208 observations / 42 windows prepared. Failed attempts retained. Raw: `results/u-self-links-20261009.tar.gz`; summary: `results/u-self-links-20261009/summary.json`. New narrow contracts frozen while testing the operator-approved typed-object memory model. |
| Retire per-variable CPU arrays; retain original Linux section and CPU-index signatures | **0 new functions**. Canonical stock four-vCPU KVM accepts the actual `.data..percpu` but rejects its pointer producer BTF (`Invalid type_id`); typed-base read/write admission is **open**. Standard kfunc returned-memory bounds start at the returned address, whereas GS returns a relocation delta; relabeling it would be unsound. No replacement representation; GS sites remain unresolved. **WK retirement delta pending** | **Not run: prerequisite failed.** Load-only controls: existing `this_cpu_off` read admitted, write rejected read-only, delta dereference rejected scalar. Assembly pass builds; seven host suites pass, including unchanged original scheduler bodies/signatures and ordinary-memory controls. Raw: `results/u-percpu-base-20261009.tar.gz`; summary: `results/u-percpu-base-20261009/summary.json`; rule: `docs/idioms/per-cpu-pointers.md`. This continuation audits the upstream return contracts; no new execution or admission claim. Audit and four selected writer type-pass diagnostics: `results/u-next-effects-20261009.tar.gz`, `results/u-next-effects-20261009/summary.json`. |
| Close copy-only mixed saved-address choices across complete records; preserve optional siblings | Core `rcu_cblist_flush_enqueue`: **0 → 1 named admission / complete load**, canonical stock four-vCPU KVM, required **24 / 24** bytes and optional **16** bytes; all **21 BPF slots unchanged**. **Next sole full WK gain pending** | Separate canonical native / existing L1 eBPF four-vCPU KVM: **4,096 pairs / zero differences**, ten observations / two windows. Destination window: **1,024 empty + 1,024 nonempty** source lists; source window: **608 NULL + 1,440 supplied** callbacks. Original native body unchanged. Host: **seven contracts / two nullable graphs / 24 exclusions**, existing writers **26 / 27 / 21**. Raw: `results/u-store-patterns-20261009.tar.gz`; summary / coverage: `results/u-store-patterns-20261009/summary.json`, `coverage.json` |
| Prove full-width literal pointer markers in declared mutable numeric opaque storage | Core `bpf_iter_kmem_cache_new`: **0 → 1 named admission / complete load**, required **eight-byte** writable argument, paired canonical stock four-vCPU KVM. All **four BPF instruction slots unchanged**. **Next sole full WK gain pending** | Separate four-vCPU KVM: native canonical Linux / eBPF existing L1 image, **4,096 pairs / zero differences**, marker word and return observed; original native body unchanged under LLVM diff. Canonical image admitted the differential but its test-run returned unsupported (`-524`); both attempts retained. Host: **ten contracts / sixteen excluded views / one excluded atomic**, writer regression suite **26 / 27 / 21**. Raw: `results/u-literal-effects-20261009.tar.gz`; summary: `results/u-literal-effects-20261009/summary.json` |
| Close cross-record constructor graphs through fixed scalar effects and decoded KOperation footprints | Core `tlb_gather_mmu_fullmm`: **0 → 1 named admission / complete load** in paired canonical stock four-vCPU KVM; separate required **128-byte / 1,216-byte** writable arguments, original body unchanged under LLVM diff. **Next sole full WK gain pending** | Separate matching-image four-vCPU native/eBPF KVM: **4,096 pairs / zero differences**, **11 field/topology observations / three windows**, original native body unchanged under LLVM diff. Private objects and sequential atomic count updates; no concurrent ownership claim. Host: **six constructors / 22 exclusions**, BTF repeat stable. Raw: `results/u-constructor-effects-20261009.tar.gz`; summary: `results/u-constructor-effects-20261009/summary.json` |
| Preserve stock optional writable memory for closed source-record writers, including identical-layout static defaults | Core `trace_set_ring_buffer_expanded`: **0 → 1 named admission / complete load** in paired canonical stock four-vCPU KVM; original **seven-instruction body unchanged**. NULL accepted; read-only and one-byte-short records rejected at the incoming call. **Next sole full WK gain pending**; this step was not in frozen `212020Z` | Separate four-vCPU native/eBPF KVM: **4,096 pairs / zero differences**; **2,048 NULL/default + 2,048 supplied-record calls**, both objects observed, **3,904 observed field changes / zero unexpected or unselected writes**. Original native body unchanged under LLVM diff. New host suite: **four eligible / eleven excluded**. Raw: `results/u-record-effects-20261009.tar.gz`; summary and coverage: `results/u-record-effects-20261009/summary.json`, `coverage.json` |
| Canonicalize only selected exact effect loops; clean up only after actual unrolling | New regression `rcu_segcblist_advance`: **0 → 1 named admission / complete load** in paired canonical stock four-vCPU KVM, using WK's frozen type pass and the original extracted source body. Late unconditional LCSSA introduced pointer PHIs even when no loop was unrolled, breaking its field-write proof. **Next sole full WK verdict pending**; current WK type recovery also admits the old loop variant, so no exclusive gain claimed | Original native body unchanged under LLVM diff. Separate four-vCPU native/eBPF KVM: **4,096 pairs / zero differences**, all **14 observations / three windows**, **1,601 cases with observed field changes**. Private record/leaf inputs; sequential results, no concurrent RCU claim. Three loop host suites pass. Raw: `results/u-loop-normalization-20261009.tar.gz`; summary: `results/u-loop-normalization-20261009/summary.json` |
| Earlier cleanup guard (`67163d94`) plus existing V atomic writer contracts (`a03e02b1`) | **All original 14 U regressions admitted in completed WK `181325Z`**: twelve loops and two stores. **Three formerly rejected core atomic writers now admitted and closure-complete**: `ring_buffer_record_enable`, `ring_buffer_record_disable`, `refcount_dec_if_one`. These gains overlap the concurrent full-run total | `nr_processes`: **4,096 pairs / zero differences**, all 256 CPU masks, varied counts; `refcount_dec_if_one`: **4,096 pairs / zero differences**, counts 0–64, **63 observed decrements**. Separate four-vCPU native/eBPF KVM, unchanged original native bodies. Raw: `results/u-regressions-20261009.tar.gz`, `results/u-store-targeted-20261009.tar.gz`. Completed WK rows: `results/u-loop-normalization-20261009/wk-confirmation.json` |
| Existing return-address lowering, no new rule | WK's **106 unimplemented-opcode failures** split into **104 missing return-address descriptors** and two unsupported call ABIs. Three affected core bodies compile with existing matching-image L1 descriptors: `__kmalloc_cache_noprof`, `__kmalloc_cache_node_noprof`, `stop_one_cpu`. **No new canonical admission** | Compilation diagnostics only; no new execution claim. Raw: `results/u-opcode-targeted-20261009.tar.gz` |

The new loop repair leaves unselected loops unchanged and adds no bounds,
non-nullness, authority or verifier-budget change. Exact selected loops still
use upstream LLVM unrolling and preserve volatile/atomic effects. An unrelated
pointer-loop control is instruction-identical under LLVM diff; finite-effect,
constant-count and exact-count host suites pass.

WK's other two U losses, `absent_pages_in_range` and `mark_ptr_or_null_reg`,
are **not_checked**: their load entries hit the unchanged jump limit before
independent body verdicts. They are unmeasured, not new body rejections. No
loop/limit probe, full-image batch or per-CPU extension was launched. The
earlier unrestricted nullable candidate was discarded; the new optional
rule requires an explicit original-argument NULL observation and reproves
the complete field graph. The older writer host suite's stale expectations
are now repaired: existing numeric union views, full-slot clears and strided
scalar fields are checked as supported, while const objects, owned storage,
partial pointer slots, escapes and uncovered bounds remain excluded. All
actual writer bodies remain unchanged under LLVM diff; supported outlining
of a folded read-only body is measured separately from `.text` offsets.
Frozen WK and current compiler suites pass **26 writer / 27 source-layout
contracts / 21 exclusions**, including extraction, stale-extent rejection,
definition order and BTF idempotence. Optional controls still pass **4 / 11**.
This continuation changes tests only: **no new admissions or execution claim**.
Raw: `results/u-field-effects-20261009.tar.gz`; host summary:
`results/u-field-effects-20261009/summary.json`. Older failed attempts remain
in the compressed evidence. Timer writers already have required contracts in
WK `212020Z` units; no duplicate rule or U whole-image batch was added.

Paired admission used canonical stock image `2d3e88d9f`, LLVM **18.1.3**;
differential used existing L1 pin **`8ec9354cb`**, Linux **7.1.8+ #26**, image
**`07ec62c0109ae`**. Canonical assets stay in
`/workspaces/canonical/20261006-2d3e88d9f/`. Completed raw outputs are compressed;
the temporary U builds were removed. WK is the only full-image runner;
`212020Z` was already frozen before these repairs. Earlier evidence is in git
history. **Per-CPU instance arrays and their CPU-argument ABI rewrite are retired.** The original-area GS base rule is open after the canonical stock control; U owns it entirely.
