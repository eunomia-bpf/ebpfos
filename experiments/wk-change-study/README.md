# Upstream changed-function study

This family records compilation,normal-verifier attempts,binding and effects analysis for100upstream fixes. The original and changed source pairs remain distinct from live publication or execution.

[The retained summary](analysis.md) records57of100fixes reaching verifier attempts,2direct admissions,5historical checked admissions and4extern-binding failures. A later integer-field transport comparison reaches one additional changed body(54to55),whose checked retry is refused. Effects acceptance,changed-body publication and execution remain0for the stated latest study. [results.csv](results.csv) preserves every commit and raw-run field;the aggregate has no single queue job identifier.

Run the existing source-obligation controls:

```sh
python3 -m pytest -n4 verifier/runtime/tests/test_derived_source_obligations.py
```

This is a host source-analysis/control run,not reproduction of the100-fix KVM campaign. Full historical replay additionally requires the archived controller and matching compiler,kernel and source snapshots described in [config.json](config.json). Per-commit original raw paths are in results.csv,including `results/wk-change-update-20261024T233124Z` and `results/wk-change-source-replay-20261024`. The records retain compiler/verifier outcomes without presenting admission as semantic refinement or workload benefit.
