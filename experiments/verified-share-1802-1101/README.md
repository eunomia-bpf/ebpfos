# Retained census1802 and census1101 comparison

This family compares Git-published verified membership with a completed normal-load census,keeping source/image changes explicit.

Census job1101/trial1795275568176296840 returns0 after17batches:22,099/31,696entries verified(69.7217%),versus20,980/31,692(66.1997%)in1802. The difference is+1,119verified entries,+4total entries and+3.5221percentage points. Other current statuses are7,322rejected,1,551incomplete and724budget-exceeded,with0load-infrastructure rows. Reader1121/trial1795291533439807421 returns0. Different kernels and regenerated corpora prevent attributing the difference to one mechanism.

Reproduce the exact-name report:

```sh
python3 experiments/verified-share-1502-1802/compare.py --old experiments/measure/rungs/04-isolation/2026-11-20/stages/verification.csv --published-old --new /workspaces/store/trees/edit-loop-native/raw/verified-census-post1100-20261121T153927Z --old-label 1802 --new-label 1101 --old-sources experiments/measure/rungs/04-isolation/2026-11-20/stages/compilation.csv --out results/census1802-1101-example --history-range c6426300d8..a8b5e8dcc
```

This is a retained-data host reader. [Configuration](config.json),[summary](summary.json),[progress](progress.json) and [analysis](analysis.md) preserve the actual image and corpus identities. Original raw results are `/workspaces/store/trees/edit-loop-native/raw/verified-census-post1100-20261121T153927Z`. A normal-load census does not establish AOT linking,guest workload completion or invocation of every definition.
