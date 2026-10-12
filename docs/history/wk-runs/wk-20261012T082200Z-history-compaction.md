# WK historical comparison compaction

Raw host control and observations: `results/wk-20261012T082200Z/disk-retention/`. [CSV](wk-20261012T082200Z-history-compaction.csv) extracts `history-compaction.json.gz`; executed source is `history-control.py.gz`. No compiler or KVM run is repeated.

The comparison bundle contains 25 historical runs. A streaming rewrite shrinks 4,406,600,883 bytes to 30,984,099 bytes in host scratch. Per-function rows retain source names and compiled/admitted/closure flags; summary, identity and other consumed comparison metadata retain their bytes. Auxiliary dependency tables are omitted because these historical readers do not consume them. The CSV lists all three named-set cardinalities for every run. Focused retention controls verify named gains/losses, metadata reads and failed-publication safety.

One historical root lacked per-run adjacent analysis/CSV (`wk-20261009T181325Z`); its recorded summary is extracted into an adjacent record before replacement. The first compactor stopped without deleting anything when it found the missing first record; first source/log remain compressed. Historical records retain their measured scope and limits, with no re-audit or new execution claim. The full old archive remains until this analysis, CSV and recovered records are pushed.
