# Pending full-run evidence at startup

Raw: `results/wk-20261011T235356Z/startup-evidence/`. [CSV extract](wk-20261011T235356Z-startup-evidence.csv). The live full run is separately recorded in [wk-20261011T235356Z](wk-20261011T235356Z.md).

The directory already contained compiler/preparation logs and its actual guest identity, but had neither committed analysis nor CSV. `before.json.gz` records that observation before repair; no raw was deleted. The full watcher remains running. Its selected guest is `/workspaces/repository/.build/u-cpu-image-172/fixture-free-image`. No completed full result or new KVM verdict is claimed here.

`run_once` now publishes the existing explicitly incomplete analysis and small extract before compiler builds create raw logs. Existing final publication/retention still supplies completed counts and deletes payloads only after publication. The incomplete renderer also records the actual selected guest when identity metadata exists; a selected guest does not imply a completed load. The active run's pending analysis and extract are published in this commit; the next watcher process adopts the startup hook at its normal boundary.

Eight host evidence tests pass, including empty startup, selected-guest-without-verdict, and refusal to retire raw after a failed publication. Reproduce with `cd archive/experiments/wk-whole-kernel && python3 -m unittest test_evidence`. Exact runner/renderer/test sources and `tests.log.gz` are compressed in the cited directory. Diagnostic compiler/KVM calls: zero. No canonical assets are copied.
