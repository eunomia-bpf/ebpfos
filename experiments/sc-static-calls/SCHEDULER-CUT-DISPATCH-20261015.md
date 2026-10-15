| Rule / group | Advanced / admitted / lost | Differential test |
|---|---|---|
| Retain registered checked-call/reference L1 entries in the historical native cut; 159 scheduler source functions | **149 source owners / unmeasured / 0 lowering losses** | 0→152 checked calls, 0→52 typed references; all bodies LLVM-valid; 15 orchestration controls |
| WK183356 indirect-call failure group: 95 originals | **95 source owners (119 sites) / unmeasured / 0 lowering losses** | Every owner is covered by the same class check; no whole/module compilation or KVM batch |

The preparation subset dropped every checked entry because its ordinary native
boundary predates dispatch. Keep actual self-bound L1 registrations from the
supplied catalog. The exact subset gains85 rows (62 dispatch,23 reference),
removes no previous row and makes none of827 scheduler originals native.
Explicit exclusions, original-body restrictions and existing contracts remain.
The actual image importer still checks registrations, complete source graphs,
argument contracts and explicit verifier-visible failure exits.

Both published images produce identical scoped site/status reports. All32
reference symbols were checked on each:23 match and nine still refuse, covering14
unlowered uses. The coherent image does not repair those source/native graph
conflicts. No compiler gain, admission, execution or closure gain is claimed
from these source checks; WK must rebuild preparation with this change.

[Functions](SCHEDULER-CUT-DISPATCH-20261015-functions.csv),
[counts](SCHEDULER-CUT-DISPATCH-20261015-counts.csv),
[reference graphs](SCHEDULER-CUT-DISPATCH-20261015-references.csv),
[identities](SCHEDULER-CUT-DISPATCH-20261015-identities.csv).
Raw: `results/sc-coherent-dispatch-20261015/evidence.tar.gz`.
Canonical inputs and both images were borrowed in place. Initial diagnostic
selection incorrectly included dependency rows and then encountered a null
cause; corrected module membership and null handling pass, with receipts kept.
