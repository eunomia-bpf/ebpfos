# Per-process kernel configuration

This family binds configuration-dependent kernel versions to selected processes and observes peers in the same guest. It covers low-address mapping, Wine, allocation policy and scoped debugging on retained Native/AOT images.

The [final mapping records](final-20261122/results.csv) retain seven boots per arm: Native jobs1910–1913 and AOT jobs1916–1919. The selected process uses the bound mapping setting while the peer keeps the machine value. The [application summary](../usecases/summary-20261128.md) records PostgreSQL process-bound medians of 1,414.718661 TPS (job2023, Native) and 1,669.156579 TPS (job2030, AOT), each over three boots with publication/restoration 1/1. Those allocation graphs load 1 trusted / 0 verified program, providing isolation without a normal-verifier proof.

Reproduce one mapping comparison with the existing generated version and workload inputs:

```sh
python3 -m tools.eval.scopes.runner --tree /workspaces/store/trees/edit-loop-native --raw /workspaces/store/trees/edit-loop-native/raw/case1 --boots 1 --image native --arms machine-off,process-on --label mapping-example run
```

Add `--dry-run` for preparation. The raw root must contain the existing generated configuration version; this command selects it rather than regenerating the kernel. The recorded jobs use four-vCPU KVM guests. Original final-arm data lives under `/workspaces/store/trees/edit-loop-native/raw/case1/20261122-restored-config-native-machine-off` and sibling arm directories, each named in the CSV's raw column.

[analysis.md](analysis.md) retains earlier attempts and debug observations; [the final results](final-20261122/results.csv) and application summary distinguish functional scope, actual load tier and separate service windows.

The original raw path is on the producing system and is not present in this documentation Workspace. Retrieve the matching retained inputs and archives to reproduce that cohort; the committed tables remain available independently.
