# Atomic raw-hook registration — historical result

The native/eBPF coexistence route is retired. This record does not contribute to current whole-image or closure-complete coverage; current admission comes from [WK](../../../experiments/wk-whole-kernel/STATUS.md).

| Recorded change | Functions newly admitted | Differential test |
|---|---:|---|
| Kernel `9d339108f`: register atomic effects on component raw tracepoints | 0 (13 compiled, six loaded before/after) | Load-only four-vCPU KVM; composed execution unmeasured |

Two targeted failures moved from permission denial to unsupported typed-pointer arguments. The remaining failures were missing extern BTF and read-only fields. An earlier harness attempt returned `EINVAL` for sleepable raw-tracepoint flags. These observations used the development kernel and are not matching-image BusyBox execution.

[Full technical record, raw paths and historical next step](../../history/2026-10-10-u-imports-rounds.md#atomic-raw-hook-report-before-historical-relocation) preserves the original report. Its removed loader is linked at the original source commit; it is not a current recipe. [Preservation/reference audit](../../results/docs-cleanup-u-atomic-history-20261010.tar.gz). [Retirement lesson](../../lessons/transitional-removal.md).
