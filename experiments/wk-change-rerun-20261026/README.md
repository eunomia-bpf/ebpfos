# Direct-mode upstream-fix rerun

This family records the direct-mode rerun of100upstream fixes with the original source-pair and effects-analysis observations retained.

[The summary](analysis.md) reports156function targets,103configured source pairs and74BPF emissions. Fifty-seven fixes reach verification;4contain binding failures,with2overlaps,and41reach neither. Two functions admit directly. All156rows request direct mode with0checked functions/retries. The initial effects reader finds23checkable pairs and6accepted,including1also directly admitted;the later callback-return recheck changes3allowances and leaves0also directly admitted. Both original and successor records remain linked from the analysis.

Run one existing source-obligation control set:

```sh
python3 -m pytest -n4 verifier/runtime/tests/test_derived_source_obligations.py
```

This current host control is separate from the historical direct-load cohort. Exact campaign replay requires its archived controller and matching inputs in [config.json](config.json). Original raw directories are `results/wk-change-rerun-20261026/compile/` and `results/wk-change-rerun-20261026/effects/`;[summary rows](results.csv) and [per-fix rows](study/results.csv) preserve the named run instead of a single queue job ID. No changed body is published or executed by this study,and no whole-image gain is inferred.
