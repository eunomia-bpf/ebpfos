# Loop compiler diagnostics

Native function-route, caller argument-helper and direct-slot test drivers
are removed. Their [reports](../../../history/toolchain-before-end-state/p-loop-native-entries/README.md)
are historical; do not execute frozen copies of removed producers.

The C++ loop passes and host tests in `tools/componentizer/plan/` remain.
The host checkpoint test uses a typed fixture context with direct pointers,
not the retired native token/caller interface. It checks original versus
stepped effects and final-only results; it establishes no stock admission.
The generic arithmetic/state source fixtures here remain compiler inputs.

Complete source closures still need stock admission in their checked caller
contexts and real KVM execution against native Linux run separately. The
compiled re-entry runtime, context retention and arbitrary closure handling
remain design obligations; see [design](../../../../docs/design.md) and
[current measurement](../../../../experiments/m2-busybox-set/STATUS.md).
