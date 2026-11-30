# Source-policy cleanup records

This family records a historical source cleanup and its actual validation outcomes. Location inventories retain original source revisions so removed lines remain attributable.

[The kernel inventory](kernel.csv) records373original sites:339removed,31retained protections,2upstream relaxations and1remaining site at the recorded cut. The partial [tools inventory](tools.csv) records841deleted sites,70remaining rows and3retained protections. [results.csv](results.csv) retains59observations,including job1032's focused compilation rc0/12.39s and failed preparation1031 rc2/1.23s. Those source/build diagnostics do not establish guest execution.

Run the existing source-side inventory reader:

```sh
python3 -m tools.eval.refusals --config experiments/refusals/config.json --out results/source-policy-inventory
```

This produces a current inventory report without deleting source or changing the verifier. Its scope is the shared reader configuration;the historical kernel/tools cut remains the CSV snapshot linked above. [analysis.md](analysis.md) and [config.json](config.json) identify the original cut commits and exact failed/passing observations. Raw outputs live under the recorded tree's `raw/steps-kernel-check-removal-*` paths and the per-job raw locations in results.csv. No new verification or performance claim is inferred from the cleanup totals.
