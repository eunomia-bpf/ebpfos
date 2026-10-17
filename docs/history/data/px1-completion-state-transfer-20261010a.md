# Completion counts through replacement

Recorded from `results/px1-completion-state-transfer-20261010a/`. A GCC 13.3.0 native module runs in a four-vCPU KVM guest with Linux 7.1.8-00269-gb809cfaaf37b-dirty #63. The existing kernel image is booted in place. Native completion operations supply zero, one, repeated or persistent `complete_all` state, optionally consume one token, then select unchanged storage or an initialized replacement.

The [wait extract](px1-completion-state-transfer-20261010a.waits.csv) retains exact-count copying, Boolean copying and clearing, each against a separately executed unchanged control with the same inputs. Exact copying preserves subsequent timed-wait results and count history. Boolean copying initially agrees with the readiness predicate but loses additional successful waits for repeated tokens and persistent completion. Clearing loses already available progress. With no later producer, those lost waits expire. The [terminal verdict](px1-completion-state-transfer-20261010a.verdict.csv) passes these designed comparisons, including the deliberately incorrect replacements.

Both completion objects remain resident; transfer initializes new locks/list heads and copies semantic state under both queue locks while no producer, old user or waiter runs concurrently. Reset happens only after all uses end. Original storage remains readable but is not used after replacement, so this is an exclusive-use state-copy control rather than reference revocation or code reclamation.

Current assessment: a Boolean readiness test does not describe the whole completion protocol. Transfer intervals include locking/state selection; repeated timing values across waits describe one selection and must not be counted as independent migrations. Timed waits include native scheduling and timeout granularity. The owner [analysis](../../../experiments/proto/archive/runtime/completion-state-transfer/analysis.md) and [lesson](../../lessons/px1-completion-state-transfer.md) retain these limits. The [original extracts](INDEX.md) preserve saved build and guest observations. No eBPF admission or general replacement pause bound follows.

Storage, date and raw status are in the [index](INDEX.md). Raw is younger than a day and remains retained. No compiler or guest was run in this data review.

Reader inspection version: 9. Table format revision: 2. Key-data format revision: 2.
