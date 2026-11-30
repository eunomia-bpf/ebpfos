# Historical verifier-class experiments

This family retains focused,unchanged-object comparisons of verifier classes and their successor failures. These are historical measurements with their recorded kernel rules and budgets;they are not instructions to change the current verifier.

[The83-root budget-class record](budgets-20261028/analysis.md) reports independent root proofs34to38,complete objects0to5 and0lost proofs. All83call bindings match. The baseline's recovered iov_iter_alignment proof is not counted as a budget gain. Saved timed-out and incomplete attempts remain part of the record. The original run is `u-priority4-20261027`;[counts](budgets-20261028/counts.csv) and [per-root results](budgets-20261028/results.csv) retain the scope instead of a whole-image gain.

Reproduce one current retained-diagnostic report:

```sh
python3 -m tools.eval.refusals --tree /workspaces/store/trees/edit-loop-native --out results/verifier-class-report
```

This host reader loads no program and changes no verifier setting. It classifies the current tree's recorded outcomes;exact historical KVM comparison additionally requires the saved matching kernels and BPF objects in [config.json](budgets-20261028/config.json). Original raw output is `results/u-priority4-20261027/`. Normal proof,complete-object acceptance,actual execution and image coverage remain separate quantities.
