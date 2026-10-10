# U: checked typed stores landed, 2026-10-10

| Rule | Functions newly admitted in WK | Differential test |
| --- | --- | --- |
| Generic typed-store checks, per-function authority, nullable reloads and retained RCU field lifetime | Awaiting WK's next full run; no gain attributed | Two-level canonical read 64/64; source-checked list insertion 64/64 complete topology/effects, native Linux in a separate guest |

Kernel **`094d11884c9d6c038aa5d55c0b821d88e0166aa5`** was pushed before the
parent gitlink. The destination-only hook is removed. No private program type,
execution fixture, verifier budget change or native route landed. Named IR
write sets bind to final libbpf function records before loading; eight
[host binding checks](typed-store-authority-binding-20261010.csv) pass.
**Safety-proof annotations added: 0; non-null read promotions: 0.**

The new load-only counterexample stored a NULL-checked RCU task pointer into
ordinary `task_struct.last_wakee`: eleven instructions admitted, never executed.
Writer execution stopped immediately. The generic rule now requires the
destination field to preserve the modeled RCU lifetime; it also retains that
contract after an ordinary parent walk. The two negatives reject at seven/nine
instructions: `pointer store: RCU lifetime would escape through ordinary field`.
[Before verdicts](typed-store-rcu-counterexample-20261010.csv).

Final **four-vCPU KVM** on the landed rule plus the separate
[execution fixture](../../tests/typed-pointer-stores/l1-execution-fixture.patch):
**12 admit / 38 reject / 2 prerequisites unmeasured**.
[All 52 messages](typed-store-landing-20261010.csv),
[128 differential pairs](typed-store-landing-differential-20261010.csv),
[image and fixture identities](typed-store-landing-identities-20261010.csv).
LLVM 18.1.3, pahole 1.31; unchanged verifier limits. Canonical IR/BTF/native
image are referenced in place at `/workspaces/canonical/20261006-2d3e88d9f/`.
The fixture was removed after the run; the kernel working tree is clean.

NULL reload remains rejected; explicit source conditions admit. Required scalar,
pointee, authority, global-call and expired-resource negatives reject. Canonical
LRU (list add/del) rejects on a nullable destination, hlist add on nullable
pointer arithmetic, hlist delete has unresolved `kfree` and no verifier verdict,
and rbtree insert/erase reject scalar parent addresses. Original-storage per-CPU
struct read/write controls admit load-only; current-task slot typing remains
open. The valid insertion comparison establishes neither canonical LRU execution
nor native fault equivalence. Construction/publication and shared non-null
facts remain conservative; no unchecked annotation substitutes for them.

Raw: `results/u-typed-store-landing-20261010/`: `before/` preserves the unsafe
admission, `after/` and `retained-scope/` the intermediate corrections, `final/`
the landed-source run. Commands, serial/verifier logs, source/field/object
snapshots, configuration and product build logs are retained. Product object
build and checkpatch pass; initial fixture-split and pinned-header failures are
retained as host diagnostics. Active `.build/u-nullable-store-*` directories
are reused for the next memory-model step. Raw retires only after this analysis
and extracts are pushed; its byte-verified archive will remain.

Pushed evidence is now byte-verified in
`results/u-typed-store-landing-20261010.tar.gz`: **146 files, 52,655,004 raw
bytes, 7,121,197 compressed bytes**. [Inventory and archive hash](typed-store-landing-retention-20261010.csv).
The loose directory is retired after this inventory/update is pushed. Canonical
inputs are untouched; the two active build directories remain for continuing
construction/publication and storage work, rather than a duplicate WK batch.
