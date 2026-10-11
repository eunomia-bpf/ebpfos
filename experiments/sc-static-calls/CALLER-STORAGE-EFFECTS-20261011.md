# Known caller storage after export

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| Check known callers' storage domains independently of public callable inputs | 0 claimed; 21 dropped effect checks restored, WK acceptance pending | Old compiler fails export control; repaired compiler suites and unchanged actual-body checks pass; no KVM |

All three recorded callers of CORE `dequeue_entities` are materialized:
`dequeue_task_fair`, `task_dead_fair`, `pick_next_entity`. Across its 35 stores,
canonical IR retains **12 data-only / 23 unresolved** classifications.
WK `175901` prepared IR previously gave **33 / 2**: exporting the helper
skipped its known incoming storage because callable inputs were open. The
generic C++ rule restores **12 / 23** without changing either body's
instructions. The selected pointer merge in `pick_next_entity` still lacks a
complete incoming span proof; a nominal `sched_entity` declaration does not
replace it. Two separate CPU-offset writes also remain unresolved.

Export and address-escape controls preserve callback overlays. Public
primitive parameters cannot borrow storage contracts from actual callers;
native extents remain checked and public callback values remain open.
These are conservative compiler checks, not a closed target set or admission
gain. The [earlier two-body recoveries](SOURCE-MERGE-EFFECTS-20261011.md) did
not include this caller context.

Priority remains clock/APIC: saved M2 ranks clock at **1,491 CORE / 14,389
image** roots and APIC read at **1,485 / 14,368**. Completed WK `145603`
has **17,625 compiled / 2,978 own-body / 2,753 closure-complete**, no SC-owned
loss, and APIC read/write block **12,617 / 12,616** overlapping compiled
closures. WK `175901` has a compiler checkpoint of **17,638 emitted**, with
APIC read blocking **12,275**; its admission and closure counts remain pending.
No SC whole-image batch or execution fixture was run.

[Key CSV](caller-storage-effects-20261011.csv): 167 data rows. Raw frozen
sources, scoped queries, outputs, unchanged-body checks and compiler controls:
`results/sc-core-cpu-select-effects-20261011/`, compressed after publication
to `results/sc-core-cpu-select-effects-20261011.tar.gz`. Baseline `5d33eb703`,
libbpf headers `3fde97bea`; LLVM 18.1.3. Canonical IR/BTF under
`/workspaces/canonical/20261006-2d3e88d9f/` and WK's prepared IR were read in
place. Other source effects remain unread in these scoped queries, so they
cannot publish complete image bindings.
