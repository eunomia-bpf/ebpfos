# Retained syscall and selftest comparisons

This family compares the outcomes of the same prebuilt tests on retained Native and AOT images. Exit codes and verdict lists remain visible, including matching failures, skips and signals.

| Suite | Producer / reader jobs | Identical / compared | Exit-0 cases per image | Record |
|---|---|---:|---:|---|
| LTP syscall tests |1975 / 1987|214 / 214|200|[report](ltp/final-20261122/analysis.md)|
| Kernel selftests |1976 / 2016|125 / 125|70|[report](kselftest/final-20261122/analysis.md)|

Both use the frozen c6426300d8 isolation images. Thus all 339 compared outcomes match; the table does not describe 339 passing tests. The producers reuse binaries and record zero host compiler/linker/archive invocations.

Reproduce one selftest comparison from the retained payload archive:

```sh
python3 -m tools.eval.correctness.kselftest --tree /workspaces/store/trees/edit-loop-native --out results/kselftest-example --cases-archive /workspaces/store/trees/edit-loop-native/raw/kselftest-20261111b/work-native/run-guest/fast-initramfs.gz --timeout 40 --arms native,aot
```

Add `--dry-run` to list the retained inputs. The matching kernel images and test payload must be available. Original raw outputs are `/workspaces/store/trees/edit-loop-native/raw/real-kselftest-final-20261122` and the LTP raw location in its [configuration](ltp/final-20261122/config.json). The suite result CSVs retain each case's actual outcome.

Registered program counters report their own observations; they do not enumerate all statically linked AOT bodies. The complete dynamically executed definition count remains unknown. These finite differential outcomes are the tested correctness scope.

The original raw path is on the producing system and is not present in this documentation Workspace. Retrieve the matching retained inputs and archives to reproduce that cohort; the committed tables remain available independently.
