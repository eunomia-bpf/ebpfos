# Historical source-rule inventory

This family preserves the November4source-policy snapshot and its retained diagnostics. [result.json](2026-11-04/result.json) records1,221deleted or disconnected rules and0remaining added policy refusals in that snapshot. [deleted.csv](2026-11-04/deleted.csv) keeps each source record;retained allocation,format and input failures remain separate from policy counts. This is a dated source inventory,not a fresh kernel-safety or application result.

Generate one current source inventory using the shared report reader:

```sh
python3 -m tools.eval.refusals --config experiments/refusals/config.json --out results/source-rule-inventory
```

This command reads and reports the configured current sources;it changes no rule and starts no guest. It does not overwrite or reproduce the historical deletion action. Exact snapshot reproduction requires its recorded source revision and original inputs. The snapshot uses a date/run identity rather than a queue job ID;its original continuation and verification sources are retained in this directory. The build record names `/var/tmp/norule-kbuild-20261104-qPcEAs/final-build.log` and rc0;continuation diagnostics originally used `/var/tmp/norule-continuation`. These transient paths are historical locations,not a promise of current availability. Current compiler,verifier and runtime decisions remain independent of those source-line totals.
