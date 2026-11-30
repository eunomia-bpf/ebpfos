# Ahead-of-time image experiments

These studies link the existing x86 JIT's emitted objects into bootable images and compare configured workloads with matching Native images. Source compilation, normal verification, trusted loading, image placement and actual calls have separate records.

The [A1 pilot](a1/analysis.md) installs 366 original bodies: 7 verified and 359 trusted, while 22,843 named functions remain native. Six boots give 21 matching comparisons. Nine AOT lcm probes make 1,179,648 calls; median call-loop costs are 63.66 ns Native and 72.08 ns AOT. The original run identifier is linked-pilot-matched; its table has no queue job identifier. Trusted-body execution supplies finite functional evidence, not verification of the image.

Run one configured image comparison using the existing runner:

```sh
python3 -m tools.eval image-workloads --config experiments/aot/a3d/rung1/config.json --out results/aot-rung1-example
```

The configuration names the required prebuilt matching images, workload files and guest settings. This example selects the recorded rung-1 comparison, separate from the A1 pilot. Retrieve those inputs before running on another host. Pilot raw data is `results/aot-a1/linked-pilot-matched/`; [runs.csv](a1/runs.csv) and [calls.csv](a1/calls.csv) retain the extracts. Later configuration measurements are recorded under experiments/measure with their own denominators and image identities.
