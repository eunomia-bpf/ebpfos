# PostgreSQL, Redis and nginx on ext4 files, four windows (job 3399)

This folder holds the committed records of use case B1 of [the use-case inventory](../../docs/evaluation/use-cases.md#b1-postgresql-redis-and-nginx-on-ext4-files-four-windows-job-3399): Three services keep their files on the same ext4 file system; a stock kernel can only run one ext4 for all of them.

The problem, the change and its scope, the setup, every recorded run with its job id and the other records of this use case are written in that section.

## Reproduce

Committed: `experiments/usecases/pg-point-read/ext4_together.py` (runner), `together.py` (shared multi-service window runner). Runner commit `726d014731`; the package is built from the 842-entry ext4 package with `live_entries.py` (the record lists 614 text targets, 70 refused, 544 accepted, and the 772 package rows). The job is submitted through the Workspace queue as `python3 -m tools.jobs submit --kvm --task <TASK> -- python3 experiments/usecases/pg-point-read/ext4_together.py ...`; the exact arguments are in the raw output folder `raw/compose-ext4-cohort`, which is outside Git.
