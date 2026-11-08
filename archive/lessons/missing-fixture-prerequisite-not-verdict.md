# An absent configured field was not a verifier rejection

A planned negative fixture supplies no safety evidence when its required field or BTF is absent and the verifier never checks the program. A false admission flag alone cannot distinguish that missing test from a real rejection. [Actual missing-field row](../archive/experiments/u-imports/typed-store-read-facts-20261010.csv).

The [October19 packaged SQLite qualification](../experiments/eval/sqlite-cli-agent-20261019/analysis.md)
repeats this at two different stages. The retained fdc2 image compiles the real
mmap wrapper,but libbpf cannot resolve its native mapping boundary;its own body
is not checked. On aa8331 the complete body admits and an entry object emits,
but the task pilot refuses the absent `bpf_ebpfos_task_view_open` API before
application execution. Neither is a verifier rejection of the policy,and the
admitted body is not a per-process execution result. Both failures remain in
the adjacent route/source CSVs;the later global CLI trial has its own plan and
scope. A usable body/native catalog and a usable publication API are separate
prerequisites,even when each worked in a different retained image.

## What happened

On 2026-10-10 [27bc0e18](https://github.com/eunomia-bpf/ebpfos/commit/27bc0e186dc81e692ddec2a5ae613d04780a5d5a) adds explicit `not tested` classification for `prerequisite_missing` and `BTF_LOAD_FAILED` in the typed-store extractor. Canonical `CONFIG_CGROUPS=n` omits the selected `cgroups` field: that matrix row has no verifier log, processed count or verdict. The renewed four-vCPU KVM control has 39 actual verdicts (nine admit/thirty reject) plus this untested prerequisite. Raw `results/u-typed-store-read-facts-20261010/`; [analysis and adjacent CSVs](../archive/experiments/u-imports/typed-store-read-facts-20261010.md), [extractor change](https://github.com/eunomia-bpf/ebpfos/blob/27bc0e186dc81e692ddec2a5ae613d04780a5d5a/tests/typed-pointer-stores/report.py).

## Root cause

The previous row representation carried `admitted=false` without a distinct verdict. Inference: interpreting all false rows as rejections would count an absent prerequisite as a checked negative. The published repair separates the actual 39 verdicts; it does not claim that the missing control ever ran. [Recorded row and classifier](../archive/experiments/u-imports/typed-store-read-facts-20261010.csv).

## Options and trade-offs

Labeling every non-admission as rejected is cheap and overstates checked coverage. Dropping the missing case hides the intended scope. Retaining `not tested` plus the concrete prerequisite costs small reporting work and preserves honest unchanged-stock evidence. Enabling the field requires another configuration/image and separately attributed test; it changes the configured Linux input, rather than completing the canonical control retroactively. No runtime performance or memory-model gain follows. [Design Measurement/P3/P4/P9](../../docs/design.md), [actual configuration and limits](../archive/experiments/u-imports/typed-store-read-facts-20261010.md).

## Decision and rule location

The [test extractor](https://github.com/eunomia-bpf/ebpfos/blob/27bc0e186dc81e692ddec2a5ae613d04780a5d5a/tests/typed-pointer-stores/report.py) owns the distinct verdict. [AGENTS.md Execution evidence](../../AGENTS.md) owns honest observed/unexecuted claims; [memory-model decision](../history/idioms/memory-model.md) retains both tested negatives and unresolved valid publication. This is reporting, not another admission gate.

## Notice it early

For every expected negative, distinguish source/BTF preparation, actual verifier invocation, verdict and execution. Inspect the raw log path and prerequisite message when processed count is absent. These are inferred review steps from this retained row, not newly run fixtures. [Complete matrix](../archive/experiments/u-imports/typed-store-read-facts-20261010.csv).

## Related lessons

[Typed-store read facts](typed-store-read-facts.md), [global verdict attribution](global-verification-attribution.md), [partial stock cohorts](partial-stock-cohort-scope.md), [configured BTF layouts](configured-btf-layout-cohort.md).

The [October20 RT private-copy test/CSV](../experiments/rt-live/shared-cow-views-20261020/analysis.md) first stopped in native Linux at `madvise`, before timed page work. Two later boots on the exact retained image return ENOSYS (38). The final test discards/refills its private page through the selected mmap/munmap entries and passes 13,120 value checks across six workload boots. The earlier failures remain separate from verifier results; no kernel configuration or verifier check changed.
