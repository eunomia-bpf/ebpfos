# Function checks and test-input records

This family preserves finite function checks, matching-image boot comparisons and host-side test/configuration diagnostics. Each row retains the distinction between a preparation check and a real guest outcome.

[The rung-1 record](analysis.md) compares Native49/AOT51:full binding550.1974s,KVM export900.9303s,AOT link167.0693s and complete continuation1,632.3658s. Both guests return0 for BusyBox and virtio with matching outputs. The named run is `native49-frame-memory`; its stable JSON receipts identify stages rather than a single queue job. Later host job970 passes3existing items in1.67s;job971 collects122guest items. Collection is not execution.

Run one existing configured guest-workload comparison:

```sh
python3 -m tools.eval image-workloads --config experiments/aot/a3d/rung1/config.json --out results/function-workload-example
```

The command consumes its configured matching images and runtime inputs and retains its own guest result directory. This focused run is separate from the full historical image continuation. [results.csv](results.csv) keeps earlier failures and subsequent controls. Original rung-1 raw output is `results/rung1-minimal/native49-frame-memory/`; later records give their exact queue trial or JUnit path. Matching short workloads do not establish arbitrary kernel equivalence or complete dynamic execution coverage.
