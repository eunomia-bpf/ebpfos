# LK diagnostics — 2026-10-07

- Native-route and native-caller drivers/generators removed; old rounds are
  [history](../../history/toolchain-before-end-state/lk-native-routes/STATUS.md).
- Compiled-call linking, BTF/source analyses, instruction lifting and the
  component runtime reference model remain. Runtime still needs eBPF compilation.
- Retained fixture/host diagnostics do not establish Linux source closure
  admission or the subsystem/switching milestone.
- Current source closure accounting belongs to
  [M2](../../../experiments/m2-busybox-set/STATUS.md), with real U/V closure tests.
- No new LK admission/execution count accompanies this removal.
