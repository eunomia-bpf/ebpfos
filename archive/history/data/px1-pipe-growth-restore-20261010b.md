# The pipe observer's writer reference prevents EOF retirement

Recorded from `results/px1-pipe-growth-restore-20261010b/`. Native GCC/G++ 13.3 build succeeds; four-vCPU/512-MiB QEMU 8.2.2 KVM boots existing Linux 7.1.8-b809cfaaf37b-dirty #63. [Timeout](px1-pipe-growth-restore-20261010b.timeout.csv) and [outcomes](px1-pipe-growth-restore-20261010b.outcomes.csv) retain the runner deadline and no measured case verdict. The console contains boot/clock notices and QEMU signal-15 termination, without a printed failing substage or pipe snapshot.

Frozen sources show BEGIN retains a writer `fget`, while the client closes its descriptor and drains until EOF before FINISH releases that reference. This ownership cycle explains the timeout by source inspection; the blocked instruction itself was not traced. Current assessment: the corrected attempt releases the observer's writer after joining the worker in GROWN. No resize success or restoration conclusion is inferred from this failed guest.

The [producer analysis](../../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md) separates these attempts and their repairs.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
