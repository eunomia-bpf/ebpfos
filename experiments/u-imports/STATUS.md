# U — effect rules, 2026-10-09

Completed canonical WK `181325Z`: **13,893 compiled / 2,809 own-body admitted /
2,584 closure-complete** of 20,965. Concurrent delta **+75 admitted / +47
closure-complete**, without exclusive U attribution. All original **14 U
regression bodies are restored**. All-eBPF boot/BusyBox remains untested.

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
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
nullable writer candidate was discarded before landing.

Paired admission used canonical stock image `2d3e88d9f`, LLVM **18.1.3**;
differential used existing L1 pin **`8ec9354cb`**, Linux **7.1.8+ #26**, image
**`07ec62c0109ae`**. Canonical assets stay in
`/workspaces/canonical/20261006-2d3e88d9f/`. Completed raw outputs are compressed;
the two temporary U builds were removed. WK is the only full-image runner;
`212020Z` was already frozen before this repair. Earlier evidence is in git
history. **Per-CPU instance-array extensions remain paused.**
