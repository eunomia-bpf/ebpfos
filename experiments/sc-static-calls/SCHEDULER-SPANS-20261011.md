# Scheduler storage effects: discovery-order candidate withheld

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Repeat validated source-view discovery after the initial type walk | 0; candidate withheld, all 116 prepared store rows unchanged | Paired C++ source analysis and LLVM verification; no KVM |

The scoped query materializes two CORE scheduler writers and their six other
direct callers from WK's saved graph. Each input supplies 116 stores.
Canonical/prepared unresolved stores are **23/11** in `dequeue_entities` and
**19/19** in `__dequeue_entity`. These are different inputs, not a compiler
gain. Repeating discovery changes no prepared row, source view or printed IR.

Prepared IR retains 28 unresolved augmented-tree stores beyond the 24-byte
`rb_node` subobject and two stores through CPU offset-table selections. The
tree walk includes integer parent links decoded by clearing tag bits; a
native child type or a container declaration at a later PHI does not establish
every incoming enclosing storage span. Unknown writes remain unknown.

[Saved priority](PRIORITY.md): clock read **1,491 CORE / 14,389 image roots**;
APIC read **1,485 / 14,368**. Completed WK `020934` remains **2,545 own-body /
2,398 closure-complete**; no SC-owned admission loss is published. Its APIC
read/write and clock hubs still block **10,601 / 10,600 / 10,597** overlapping
compiled closures. No target set closes here.

[Key CSV](scheduler-spans-20261011.csv). Raw
`results/sc-scheduler-spans-20261011/`, compressed after publication as
`results/sc-scheduler-spans-20261011.tar.gz`, retains frozen C++ sources,
queries, four outputs, queried IR, identities and comparisons. Canonical
inputs and WK prepared IR are referenced in place; no image batch or fixture
was launched.
