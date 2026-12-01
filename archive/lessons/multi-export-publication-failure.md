# A failed second binding leaves the first published

Verification of every candidate does not make separate export attachments a
transaction. Restoring a binding also does not reverse state changes made
through it. The [two-helper prototype](../../experiments/proto/archive/runtime/two-helper-publication/README.md)
measured both limits with actual stock compiled execution.

In `results/proto-two-helper-publication-20261011-01/`, all 32 second
`freplace` attachments returned `-EBUSY` because the B target was occupied.
Candidate A had already attached successfully. All 16 calls deliberately
allowed before rollback used new A and original B. Destroying A's link restored
future original/original calls but retained new A's state increment in every
case. Sixteen controls withholding entries kept both counters at zero through
rollback. Subsequent successful two-helper publication worked in all trials.
Separate native static-call runs matched the 144 functional calls per guest;
they did not measure the BPF attachment failure. All 97 loads admitted with
unchanged verifier budgets. [Analysis and CSVs](../../experiments/proto/archive/runtime/two-helper-publication/analysis.md).

The stock attachment operation acts on one target and rejects an already
occupied target. It does not unwind a previously attached different target.
Link destruction changes future call selection; it has no inverse for a
helper's data stores. This is expected operation scope, not a stock kernel bug.

The runtime must maintain its existing entry exclusion through publication
and recovery of all affected exports, rather than equating preverification
or restored bindings with successful rollback. The control here withheld
entries in a test schedule; it neither implements nor proves a concurrent
compiled gate. No new verifier or product rule follows. The obligation remains
in [Design Safety](../../docs/design.md), and prototype scope remains in
[CONTRIBUTING.md](../../CONTRIBUTING.md).

Related: [mutable binding during a live call](px1-rcu-publication-retirement.md),
[native compensation limits](px1-notifier-robust-rollback.md).

The October14 [compiled initial-publication repair/CSVs](../archive/experiments/rt-component-runtime/native-entry/bootstrap-analysis.md)
repeats this failure before the first complete component exists. With one free
descriptor slot, the first individual bind succeeds, the next returns EMFILE,
and the group inverse refuses EBUSY because the set is only partly BOUND.
Fresh sets now start ABSENT at epoch zero and use compiled `set_bind` for
their first publication as well as reactivation. Actual KVM prefix reversal
restores the descriptor slot, preserves the temporary binding epoch and lets
the complete retry publish at epoch one; a stale inverse cannot remove it.
The83-check six-entry run and fresh119-check filesystem lifecycle retain
compatible per-entry publication scope, not atomic all-entry state rollback.
