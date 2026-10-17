# Restoring pipe capacity retains the resumed writer's new history

Recorded from `results/px1-pipe-growth-restore-20261010c/`. Native GCC/G++ 13.3/GNU ld 2.42 module/client run in four-vCPU/512-MiB QEMU 8.2.2 KVM on existing Linux 7.1.8-b809cfaaf37b-dirty #63. [Commands](px1-pipe-growth-restore-20261010c.commands.csv) preserve setup. [Outcomes](px1-pipe-growth-restore-20261010c.outcomes.csv) retain no-worker, zero-progress and partial-progress modes, short/page tails, two hold durations and repetitions, every emitted snapshot field and final verdict. Guest exits successfully.

The original two-slot pipe contains old pages; growth to four slots lets the same entered native write finish its new tail before any read. Restoring two slots then fails EBUSY for active-worker cases because three buffers remain. The rejection preserves ring/page/method identities and accounting across an actual RCU grace period. Reading an old page permits a later successful capacity restoration, but that read is an external effect: the completed write and new tail remain. Some scalar counters match their initial values while byte/page history differs. No-worker controls can restore before reading.

The corrected observer joins with persistent completion and releases its private writer reference before EOF drain, retaining only the reader needed for snapshots. It edits no native pipe/wait fields. TSC instability before module load remains in raw; monotonic/ktime intervals establish ordered observation windows without latency guarantees. Current assessment: the [producer analysis](../../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md) retains the distinction between capacity inversion and semantic rollback. This native control proves no compiled replacement, old-code retirement, allocation failure coverage, arbitrary concurrency, stock admission or WK gain.

The [producer analysis](../../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md) separates these attempts and their repairs.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
