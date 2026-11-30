# Pointer provenance and physical entry ABI

This family studies how source pointer descriptions correspond to the actual physical ABI of retained compiled roots. It distinguishes instruction preservation, the first verifier refusal and callable binding.

[The32-root matched replay](2026-11-02/analysis.md) retains byte-identical final executable sections. Pointer-provenance first refusals change32to30;two roots advance to EPROTOTYPE(-91)native-callable binding failures. Both arms retain0verified/32trusted and0native/missing roots. Thus the ABI metadata correction gives0new verified definitions in this fixed-image sample. The run identifier is `vpointer-2026-11-02`;the result table supplies no queue job number.

Run the shared retained-diagnostic classifier:

```sh
python3 -m tools.eval.refusals --tree /workspaces/store/trees/edit-loop-native --out results/pointer-refusal-classes
```

This is a host report over the current tree's recorded loads,not a replay or extrapolation of the32-root historical cohort. Exact cohort replay requires the matching Native49 image,prepared before/after packages and loader named in [config.json](2026-11-02/config.json). Original raw results are `results/vpointer-2026-11-02/`;[per-root results](2026-11-02/results.csv) retain actual errno and successor diagnostics. Current image paths are not substituted for the historical ABI environment.
