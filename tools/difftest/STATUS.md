# Differential comparator status

- Retained: seeded traces, complete byte comparison, separate native Linux
  oracle, incorrect-adapter diagnostics and optional host test interfaces.
- Removed: native takeover coverage/driver gates, live-route KVM runner and
  generated native-route manifests. Historical reports are in
  `docs/history/toolchain-before-end-state/difftest/`.
- Current source-closure pilots and stock admission are reported in
  `docs/idioms/` and `experiments/m2-busybox-set/STATUS.md`.
- Host controls are diagnostics. No KVM admission or running gain is
  inferred from comparator success.
- After removal, all six identical-oracle controls pass and all six
  deliberately incorrect adapters are detected at seed 7 / 400 requested
  operations. The retained shell scripts pass syntax checks.
- Raw: `results/u-difftest-removal-20261007/host-controls.log` and
  `results/u-difftest-removal-20261007/comparator-logs.tar.gz`.
