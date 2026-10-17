# Pipe restoration observer stops at the native frame limit

Recorded from `results/px1-pipe-growth-restore-20261010a/`. GCC 13.3 native Kbuild rejects `control_ioctl` because its local multi-snapshot input record exceeds the unchanged kernel frame limit. [Build failure](px1-pipe-growth-restore-20261010a.build-failure.csv) retains actual command, failed return and frame/limit values; [outcomes](px1-pipe-growth-restore-20261010a.outcomes.csv) identifies this as a host diagnostic with no guest. Frozen probe/Makefile preserve the failing source. Current assessment: the later repair uses static observer storage under the existing control mutex, without relaxing warnings. This attempt supplies no pipe state, BPF verifier or execution result.

The [producer analysis](../../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md) separates these attempts and their repairs.

Storage, date and raw status are in the [index](INDEX.md). Raw retirement follows publication of the analysis and all extracts, subject to age and active-use limits. No compiler or guest ran for this data review.

Reader inspection version: 11. Table format revision: 2. Key-data format revision: 2.
