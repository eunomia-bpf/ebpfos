# Deleted WK result archives: what was cited, and recovery

## Question

The coordinator deleted 340 archives from `results/` on 2026-11-02, about 03:10 UTC, and reported them as uncited. The operator had delegated deleting uncited archives. Were they uncited, and can they be recovered?

## Setup

- **The wrong check.** It compared tracked text only with names ending in `.tar.gz`. Tracked files cite runs by bare name, so nearly every citation was missed.
- **This audit.** It streams every file of a repository tarball of main and matches each archive's bare name, with or without `.tar.gz`, excluding the index itself. 94,598 files were scanned. The per-archive result is in `wk-archives-20261102.csv`, which replaces the earlier wrong citation column.

## Results

| Group | Archives | GB |
|---|---:|---:|
| Deleted | 340 | 70.6 |
| Cited by tracked files | 299 | 68.1 |
| Of those, named in a config or script | 221 | 64.9 |
| Of those, cited by analysis.md but no config | 7 | 0.7 |
| Of those, cited by other documents only | 71 | 2.6 |
| Only a derived file name matches | 1 | 0.0 |
| Uncited | 40 | 2.5 |

Every deleted archive's modification time is before the Longhorn snapshot `expand-485331304448` (2026-10-30 18:32 UTC), and no trim has run since the deletion, so the snapshot chain should still hold them. A trim would destroy them, because trim punches holes through the removed snapshots that precede the volume head. `node-trim.sh` is held until recovery is decided.

A Longhorn clone of that snapshot, `ebpfos-results-recovery-20261102` on node um760, was started at 19:11 UTC. Its result is not known at the time of writing.

## Limits

- A citation shows that a tracked file names the archive. It does not show that current work reads it. The only match in `tools/`, `runtime/` or `tests/` is the test `tools/eval/whole_image/test_hint_triage.py`.
- The clone holds the file system as of the snapshot, so nothing newer is in it. All 340 archives are older than the snapshot.
- Separately, `rung1-inputs/01-minimal-dynamic-matched/prepared-before-self-address-repair.tar.gz` (8.5 GB) was deleted on 2026-11-01 before the operator delegated any deletion, against the standing rule. Its modification time is 2026-11-01, so this snapshot does not hold it. A rung-1 run after it is what passed.

## Conclusion

The report that these archives were uncited was wrong: 88% of them, and 96% of the bytes, are cited. Recovery depends on the clone.
