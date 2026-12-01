# Lessons review: field phases and callback producers

The review continues from `e155f9f0a011561b62ff64093470e6dbc8451b98`
through fixed source `a554703cc2537ca1b2fb656feb131436ade5ada2`, on
2026-10-10. The [adjacent key CSV](2026-10-10-lessons-phases-and-producer-drains-followup.csv)
records 32 complete parent commit bodies, 12 complete changed data analyses,
nine complete primary documents, chronological document deltas and selected
source checks. The interval changes 107 paths; that count is an inventory,
not a claim that every source or CSV was independently audited. No new
kernel pin, design change or idiom change occurs in this interval.

Earlier coverage of the first commit onward, stopped workstreams, design pivots and
idioms remains in the [preceding review](2026-10-10-lessons-checked-stores-and-core-cuts-followup.md),
its predecessors and the [H1](before-2026-10-reading.md)/
[H2](2026-10-01-to-06-reading.md) records. This continuation reads the new
era records; it does not repeat those earlier full readings or claim to have
reread the entire catalog. Current design and workstream instructions were checked.

Four existing lessons gain trade-offs or early detection guidance:

| Problem | Existing lesson and evidence | Scope |
|---|---|---|
| Byte offsets mistaken for BTF member numbers | [Field identity](../lessons/llvm-btf-member-index-mismatch.md); [saved hub correction](data/sc-hub-binding-effects-20261009.tar.gz.md) | Historical diagnostic correction; product analysis unchanged, no admission gain |
| LLVM inspection ranges used as mutation APIs | [Explicit mutation](../lessons/llvm-metadata-operands-are-not-mutable-range.md); [list/tree host failures](data/proto-list-tree-writer-phases-20261010.host-failures.csv) | Public per-node alias erasure preserves uses; host failure and later native execution stay separate |
| A normal linked state mistaken for a universal field invariant | [Memory model](../lessons/typed-memory-model.md); [native phase analysis](data/proto-list-tree-writer-phases-20261010.md) | NULL/poison/integer encodings remain real Linux states; inferred phase labels and unresolved writers do not close a proof |
| A callback barrier mistaken for producer closure | [Effect retirement](../lessons/effect-ledger-retirement.md); [native chain](../../experiments/proto/archive/runtime/exit-rcu-descendants/analysis.md) | 36 cases/84 callbacks; first barrier leaves 16 cases incomplete and 30 later invocations; no compiled runtime or retirement |

Each edited lesson retains all original non-heading text and has the six
requested sections. All 88 local links in those four files exist; local
anchors and documentation whitespace are checked separately at publication.
No duplicate lesson is added. The producer already extends the
[user-join lesson](../lessons/px1-user-thread-join-kernel-exit.md),
[macro lesson](../lessons/linux-current-macro-is-not-a-local-variable.md),
[mixed-plugin lesson](../lessons/mixed-plugin-inline-helper-interposition.md)
and [save-history lesson](../lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).
Their new records remain there.

The exit-release producer preserves both 24-case native guests and withdraws
the first observer's final-switch-out interpretation: acquiring `on_cpu`
before reading `TASK_DEAD` could combine values from different stages.
The corrected state-first observation is source-specific; it does not drain
scheduler-tail or queued callbacks. The descendant control queues roots
before a grace period and observes them starting afterward, then uses 2–5
barriers for finite chains, including an extra barrier after the last marker.
Selected native source checks confirm the read order, successor registration
and marker-before-return; no general synchronization proof is claimed.
[Exit-release source assessment](../../experiments/proto/archive/runtime/user-join-exit-release/analysis.md),
[descendant source assessment](../../experiments/proto/archive/runtime/exit-rcu-descendants/analysis.md).

The virtual-alias control has 384 native pairs/768 saves. One page frame and
equal bytes still produce different standard-history save effects through
different virtual addresses. Its paired timing includes preparation and
restoration, and supplies no isolated opcode cost or eBPF result.
[Producer assessment and CSV](../../experiments/proto/archive/native-abi/xsaveopt-virtual-aliases/analysis.md).

The [clean generic-image report](wk-runs/wk-typed-store-image-094d11884.md)
now records a completed resumed host build (181.228 seconds), unchanged
configuration, valid completed log and a queued sole-controller handoff.
It retains the interrupted attempt separately. No L1 verdict follows from
this host preparation; completed WK totals remain 13,964 compiled / 2,910
admitted / 2,699 closed. Selected stock feedback remains outside those totals.
[Fixed-source WK status](https://github.com/eunomia-bpf/ebpfos/blob/a554703cc2537ca1b2fb656feb131436ade5ada2/experiments/wk-whole-kernel/STATUS.md).

M2 history, CORE/STATUS, implementation and retirement prose were read as
chronological deltas. The data index was inspected as changed name, size and
status projections, not a fresh reading of every ledger row. Historical hub
raw retirement and U's byte-verified archive are producer/data-workstream actions;
this workstream takes no deletion or execution credit. Data analyses can retain an
earlier observation window than their linked producer; these states are not
silently promoted to the newer result.

The index is edited by individual lines, preserving other workstreams' entries and
the 28-entry Must read section. Later concurrent publications are outside
the fixed source review and remain eligible for the next continuation.
This workstream ran documentation checks only: no new lesson, results directory,
compiler/verifier/KVM run, canonical copy or raw deletion.
