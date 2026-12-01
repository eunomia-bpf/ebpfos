# Deleted WK result archives: what was cited, and recovery

## Question

The maintainer deleted 340 archives from `results/` on 2026-11-02, about 03:10 UTC, and reported them as uncited. The operator had delegated deleting uncited archives. Were they uncited, and can they be recovered?

## Setup

- **The wrong check.** It compared tracked text only with names ending in `.tar.gz`. Tracked files cite runs by bare name, so nearly every citation was missed.
- **The audit.** It streams every file of a repository tarball of main and matches each archive's bare name, with or without `.tar.gz`, excluding the index itself. 94,598 files were scanned. `wk-archives-20261102.csv` holds the per-archive result and status, and replaces the earlier wrong citation column.
- **Recovery.** All 340 predate the Longhorn snapshot `expand-485331304448`. A read-only reader took files from the replica's snapshot layers on node `will`, and each kept file matched its recorded size and passed `gzip -t`.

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
| Recovered to um760 | 159 | 0.2 |
| Lost | 181 | 70.4 |

Reading the snapshot layers reached 224 MB/s, but the network from `will` carried only 2.5 to 3.4 MB/s, so the rest needed 6 to 8 more hours with every workstream stopped. A Longhorn clone ran at 4 MB/s and was deleted.

## Decision

The operator chose on 2026-11-02 to give up the remaining archives and resume the workstreams: "A： 现在放弃剩余归档，几分钟内恢复 workstream（我的建议）". The Longhorn trim that followed destroyed the snapshot copies. The workstreams had been stopped from 19:17 to 23:57 UTC.

## Limits

- A citation shows that a tracked file names the archive. It does not show that current work reads it. The one match under `tools/`, `runtime/` or `tests/` is `tools/eval/whole_image/test_hint_triage.py`, which only uses such a name for a fixture.
- Experiments whose configs name a lost archive can no longer be replayed from raw data. Their analysis and CSV extracts in Git are unaffected.
- `rung1-inputs/01-minimal-dynamic-matched/prepared-before-self-address-repair.tar.gz` (8.5 GB) was also deleted, on 2026-11-01, before any delegation. It is newer than the snapshot and is lost.

## Conclusion

The report that these archives were uncited was wrong: 88% of them, and 96% of the bytes, are cited. 181 archives (70.4 GB) are permanently lost by the maintainer's decision. From now on, large unimportant raw files that can be rebuilt may be deleted directly: "以后实验的不重要的大体积原始文件只要能重复构建生成出来的就可以直接删掉".
