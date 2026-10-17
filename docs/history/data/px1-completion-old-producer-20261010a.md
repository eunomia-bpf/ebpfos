# Completion replacement with a saved producer reference

Recorded from `results/px1-completion-old-producer-20261010a/`. A native GCC 13.3.0 module executes in a four-vCPU KVM guest, Linux 7.1.8-00269-gb809cfaaf37b-dirty #63. A producer first captures the original completion pointer. The controller compares unchanged storage, exact-count replacement with the stale producer target, and replacement with explicit producer retargeting. The consumer drains an optional initial token and parks before the later producer is released to call native `complete` or `complete_all`.

The [case extract](px1-completion-old-producer-20261010a.cases.csv) retains queue membership, captured/active targets, old/new counts, wait results and later token consumption. Exact count copying alone leaves the subsequent notification on the old object, so the replacement waiter expires despite the signal. Unchanged and explicitly retargeted controls deliver to the active waiter. Retargeting is a deliberate synchronized fixture action, not a general solution for arbitrary outstanding references. Both objects/code remain resident, with no old-reference reclamation.

The [terminal verdict](px1-wait-transfer-pending-wake-20261010b.verdict.csv) passes the designed stale-target comparison and cleanup. Timing retains selection, signal and waiting as separate intervals; clock and scheduling costs prohibit interpreting them as a general replacement pause. Original extracts in the [index](INDEX.md) keep build and guest observations.

Current assessment: this extends the [exclusive-use count-copy control](px1-completion-state-transfer-20261010a.md) to a specific retained producer reference. Correct scalar state does not redirect future writes. It establishes no concurrent reclamation, rollback, arbitrary handle migration or eBPF admission. The [completion lesson](../../lessons/px1-completion-state-transfer.md) records the state-copy and saved-reference boundaries.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
