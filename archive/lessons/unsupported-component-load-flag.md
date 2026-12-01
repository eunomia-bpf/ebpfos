# A newer component flag invalidated every load on the older image

A loader option supported by one development image may be rejected by an older pinned image. Applying it to a complete object cohort measures the wrong load contract before normal stock program analysis.

## What happened

The 2026-10-05 BTF global-import report retains an initial original-image replay requesting the newer L1 component flag that f696 did not support: all 784 loads failed. The corrected replay used the recorded ordinary FENTRY flags with no attach, accepted nine of 784, and matched every prior verdict and compiler stage. Raw unsupported and corrected loads: results/v-btf-global-imports-20261005.tar.gz. The LK storage record independently retains an unsupported-load-flag harness error on the old image. [Whole global-import report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-GLOBAL-IMPORTS.md), [LK old-image diagnostics](../history/toolchain-before-end-state/lk-native-routes/STATUS.md).

## Root cause

The report identifies a newer flag passed to an image without that interface. Inference: a current harness default was substituted for the frozen experiment's load mode. [Whole global-import report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-GLOBAL-IMPORTS.md), [LK old-image diagnostics](../history/toolchain-before-end-state/lk-native-routes/STATUS.md).

## Options and trade-offs

Using the actual supported recorded mode preserves a comparable stock-load diagnostic with small orchestration effort. Rebuilding for another mode establishes a different baseline and cannot retroactively repair the old comparison. Relaxing verifier semantics or interpreting pre-analysis failures as source-type rejection is excluded. The transitional component flag is retired today; compiled loading must still use real supported APIs. No runtime speed or composed execution follows from corrected admission. [Whole global-import report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-GLOBAL-IMPORTS.md), [LK old-image diagnostics](../history/toolchain-before-end-state/lk-native-routes/STATUS.md).

## Decision and rule location

The erroneous trial remained raw evidence; only the corrected ordinary loads supplied the nine-admission replay. [Design Verification and Measurement](../../docs/design.md) and [CONTRIBUTING.md](../../CONTRIBUTING.md) require actual identities and unchanged checks. The measurement configuration was repaired. [Whole global-import report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-GLOBAL-IMPORTS.md), [LK old-image diagnostics](../history/toolchain-before-end-state/lk-native-routes/STATUS.md).

## Notice it early

Record program type and flags with the image. Test one unchanged control before a full replay; a universal early failure should prompt inspection of load configuration and raw errno. [Whole global-import report](https://github.com/eunomia-bpf/ebpfos/blob/85e2410aed093991ccc466c448ea1aa7fd327428/experiments/v-verifier/BTF-GLOBAL-IMPORTS.md), [LK old-image diagnostics](../history/toolchain-before-end-state/lk-native-routes/STATUS.md).
