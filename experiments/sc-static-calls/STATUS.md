# SC: whole-image call target sets

[APIC registration effects and CSV](APIC-REGISTRATIONS-20261011.md) recover
the selected driver at four boot probe/installer loads using exact linker
sections and source initializers. APIC read/write are the current priority;
their known two-member sets remain open for writer/key and NULL-phase work.
WK admission and separate differential remain pending; clock read follows.

[Private caller paths and CSV](CALLER-PATH-SPANS-20261011.md) recover the two
remaining decimal-formatter stores in the same six-body source query. The
rule preserves scalar/access-edge correlations and all feasible storage
views; whole-image target closure, admission and differential remain pending.

[Exact returned-buffer spans and CSV](RETURNED-BUFFER-SPANS-20261011.md)
recover six scoped store classifications in the leading printk writers by
following private argument-plus-constant returns. All actual storage views,
code markers and other callee writes remain; two conditional stores were
unresolved at that step. WK admission/closure delta and KVM differential remain pending.

Latest completed WK `175901`: **17,638 compiled / 3,012 own-body / 2,784
closure-complete** out of 20,965. Its mixed compiler/image-context delta is
+13 / +34 / +31 with zero losses; no isolated SC credit. APIC read/write
remain open, blocking **12,629 / 12,628** overlapping compiled closures;
unresolved indirect target sets still stop **2,189** bodies.
[WK analysis and CSV](../../docs/history/wk-runs/wk-20261011T175901Z.md).

The selected-area, selected-container, source-merge, finite-field pointee and
frozen offset/callable-value rules have no isolated admission or closure delta
established by this mixed run. Separate KVM differentials remain pending.
The latest completed table has no SC-owned admission regression.

The [refreshed priority table and CSV](PRIORITY.md) rank WK `175901` with M2's
tool: clock read reaches 1,592 frozen CORE members / 14,927 historical image
roots; APIC read/write reach 1,586 / 14,909 and 1,586 / 14,908. These overlap
and are source counts, distinct from WK's compiled-closure ranking above.
The writer ranking now orders retained unknown effects by CORE/image reach:
printk formatting/output storage leads, ahead of the earlier tree-store
frequency screen. All 19,538 unproved writes remain obligations; no source
effect or target-set uncertainty is discarded.

The NULL-span screen reads only eight leading CORE writers from canonical IR:
`rb_erase`, `dequeue_entities`, `shrink_folio_list`, `handle_mm_fault`,
`update_cfs_rq_load_avg`, `pcpu_block_update`, `__perf_event_overflow`,
`reclaim_list_global`. All eight NULL-bearing merge spans are in `rb_erase`;
LLVM proves none non-null at the store. The proposed exclusion is withheld.
Other caller/producer bodies remain unread, so scoped store classifications
cannot replace WK's complete writer ledger. [Key data](core-null-span-screen-20261011.csv);
raw `results/sc-core-null-span-screen-20261011.tar.gz` retains the C++ query,
outputs and failed early launch followed by the successful completed build/run.
LLVM/Clang 18.1.3; canonical assets read in place, no full-image round or execution.

Rule ledger (rule → functions newly admitted → differential test):

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Rank retained source writers by CORE/image reach after WK's complete run | 0; reporting change, target sets still open | M2's four-root traversal and eight independent writer traversals agree; no new guest; [CSV](priority-175901-checks-20261011.csv) |
| Require a proved non-null selection before excluding a NULL incoming storage span | 0; candidate withheld: eight NULL-bearing CORE spans, zero non-null proofs | Eight actual CORE bodies pass LLVM verification; no lowering, fixture or KVM; [CSV](core-null-span-screen-20261011.csv) |
| Retain actual emitted direct-call targets alongside source dependencies before linking and closure measurement | 0 claimed; [saved ACPI caller gains its missing real `strlen` dependency](COMPILED-CALL-EDGES-20261011.md), WK pending | Same saved object bytes; eight artifact and 67 WK host controls pass; no KVM differential |
| Require defined pointer-freeze operands before retaining callable/key/object sets, field identities or data spans | 0 claimed; [safety repair](POINTER-FREEZES-20261011.md), WK pending; six leading source bodies contain no freezes | Old compiler fails new control; repaired boundaries and both compiler suites pass; no KVM |
| Retain NULL and adjusted tree-node inputs while checking every incoming storage domain | 0; [remaining scheduler input obligations](CORE-MERGED-INPUTS-20261011.md); no product relaxation | Actual call lacks a known-nonzero proof and nonnull contract; unchanged-body LLVM checks; no KVM |
| Retain known callers' storage domains after export or address escape, independently of callable value closure | 0 claimed; [21 dropped checks restored in a CORE scheduler body](CALLER-STORAGE-EFFECTS-20261011.md); APIC/clock stay open, WK pending | Old compiler fails new export control; repaired compiler suites and paired actual-body checks; no KVM |
| Bounded leading-array effect candidate withheld after paired applicability check | 0 claimed; [two secondary span repairs leave all 36 data classifications unchanged](CORE-RING-EFFECTS-20261011.md); no product change | Failed baseline/passing candidate compiler controls; four core source diagnostics; no KVM |
| Retain uncertainty when possibly poison integer callback address bits are frozen | 0 claimed; [compiler correctness repair](FROZEN-CALL-VALUES-20261011.md), WK pending | Failed baseline and five repaired boundaries; static/indirect compiler suites; 41 scoped core store classifications unchanged; no KVM |
| Require complete incoming storage effects on cyclic tree-pointer merges | 0; [scoped core readback](TREE-NATIVE-EFFECTS-20261011.md): `rb_erase` retains twelve unresolved stores, `rb_insert_color` none; no relaxation | All 75 canonical/prepared store classifications agree; LLVM verified, query leaves both bodies unchanged; no KVM |
| Follow frozen finite offsets only when LLVM proves their operands defined | 0 claimed; [compiler correctness repair](FROZEN-FIELD-OFFSETS-20261011.md), earlier allocator recovery retained | Failed baseline and repaired compiler boundaries; canonical/prepared checks; no KVM |
| Retain common native pointees across finite selections of pointer fields | Pending WK; [one CORE allocator write recovered](FINITE-FIELD-POINTEES-20261011.md), APIC/clock remain open | Paired actual-body compiler checks and both suites; no KVM differential |
| Retain exact source containers and incoming declarations on erased pointer merges for write effects | Pending WK; [27 two-body diagnostic recoveries](SOURCE-MERGE-EFFECTS-20261011.md), later caller-complete scoped check retains 23 scheduler stores; APIC/clock remain open | Two actual bodies LLVM-verified with identical instructions; compiler boundary suites; no KVM |

## Open problems

- `__switch_to_asm` lacks its incoming RSP binding (**10,588** compiled
  closures blocked in WK `020934`); the saved assembly failure belongs to P.
  Its unavailable effects remain. WK `175901` retains eight unresolved key
  updates and 19,538 unattributed writes; APIC/clock stay open, counts overlap.
- The source type walk follows fixed-array record elements and the first record
  in a flexible tail. The canonical tracepoint registration writer gains two
  stores to `struct callback_head.func`, both `rcu_free_old_probes`; eight other
  stores remain identical. This supplies source effects only.
- Producer-site retention and stable publication pass three compiler controls
  (28 source rows; report on/off IR byte-identical); the canonical query covers
  only seven hub writers — no closed target set or admission gain is claimed.

## Links

- [Ranking](PRIORITY.md); [source-effect prerequisites](effect-prerequisites.md)
- Older status narrative, candidate detail and the archived 2026-10-10-era ledger rows: [SC status detail before condense](../../docs/history/2026-10-11-sc-static-calls-status-detail.md)
- Raw: `results/sc-hub-source-20261010.tar.gz`, `results/sc-key-escape-20261010.tar.gz`, `results/sc-core-container-effects-20261010.tar.gz`, `results/sc-hub-verdicts-20261010.tar.gz`, `results/sc-wk-hubs-20261010.tar.gz`
- Committed extracts: `source-effects-20261010.csv`, `wk-001808-summary.csv`, `wk-001808-losses.csv`, `wk-001808-targets.csv`
