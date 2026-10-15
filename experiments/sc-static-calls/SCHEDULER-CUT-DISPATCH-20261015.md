| Rule / group | Advanced / admitted / lost | Differential test |
|---|---|---|
| Retain registered checked-call/reference L1 entries in the historical native cut; 159 scheduler source functions | **149 source owners / unmeasured / 0 lowering losses** | 0→152 checked calls, 0→52 typed references; all bodies LLVM-valid; 15 orchestration controls |
| WK183356 indirect-call failure group: 95 exact retained inputs | **95 advanced (119 sites) / unmeasured / 0 lowering losses** | 119→0 indirect calls; all input hashes match; original definitions retained;95 LLVM-valid/call-ready units |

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

The [95-input replay](SCHEDULER-CUT-DISPATCH-20261015-replay.csv) runs the
automatic checked-lowering entry on exact WK183356 extracted inputs recovered
by SHA256 from the existing cache. Both arms bind the same image descriptors;
only the preparation subset differs. [All119 sites](SCHEDULER-CUT-DISPATCH-20261015-replay-sites.csv)
use52 existing registered entries and verifier-visible terminal failure paths.
The ordinary unresolved-call precondition passes in every transformed unit;
this is not end-to-end code generation or verifier admission. No KVM ran.
Raw: `results/sc-extracted-dispatch-20261015/evidence.tar.gz`. An initial
combined report retained borrowed strings beyond their context and was invalid
UTF-8; it is excluded, retained, and corrected by owning names before rerunning
both complete arms. Earlier raw was [retired after publication](PUSHED-RAW-RETIREMENT-20261015.md).
