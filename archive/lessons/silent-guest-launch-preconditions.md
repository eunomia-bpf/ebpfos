# Guest launch prerequisites failed without a useful diagnostic

The successor KVM launcher used bare shell tests for its device, input images and output path. A failed test under `set -e` could stop preparation with a status but no description of the missing prerequisite, leaving no basis to call the attempt a compiler or verifier failure.

## What happened

On 2026-09-21 [5e298759](https://github.com/eunomia-bpf/ebpfos/commit/5e298759cf254305bec838bd6b6ed7b660d33810) replaced those bare tests in `run-selfhost-successor-stage-qemu.sh` with `require_precondition`, printing the failing condition, relevant path and original status to stderr. Conditions covered the KVM character device, required input artifacts and an unused output path. The patch also named optional source-tree checks. It establishes a diagnostic repair, without identifying one particular production launch's missing file or reporting a new guest result.

The [committed shell fixture](https://github.com/eunomia-bpf/ebpfos/blob/5e298759cf254305bec838bd6b6ed7b660d33810/tests/selfhost-successor-stage-preconditions/check.sh) injects a nonexistent device and verifies status 1, the exact diagnostic and no result directory. Its second case uses `/dev/null` to pass the character-device test and reach the missing-kernel-image condition. That is a preparation control: `/dev/null` does not demonstrate usable KVM. The fixture additionally checks shell syntax. This workstream read it and ran no launch or test.

## Root cause

The launcher depended on `test`'s exit status without labeling the failed condition. Inference from the inspected script: the same wrapper status could hide different preparation failures before QEMU started. No kernel crash, verifier rejection or root cause of a particular earlier failed run follows from that source defect. [Before/after launcher](https://github.com/eunomia-bpf/ebpfos/commit/5e298759cf254305bec838bd6b6ed7b660d33810).

## Options and trade-offs

Bare tests are small but give little causal information. Shell tracing exposes more detail, with noisy logs and possible unrelated environment output. Named checks retain the actual failure stage and path with modest orchestration effort; a character-device test still cannot prove access or a usable KVM API. Silently falling back to emulation would change the execution claim. None changes Linux semantics, stock verification or measured program performance. [Fixture scope](https://github.com/eunomia-bpf/ebpfos/blob/5e298759cf254305bec838bd6b6ed7b660d33810/tests/selfhost-successor-stage-preconditions/check.sh), [AGENTS execution evidence](../../CONTRIBUTING.md).

## Decision and rule location

The historical launcher retained failure statuses and named preparation errors. Its successor staging route is retired; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest KVM evidence and [design Measurement](../../docs/design.md) owns experiment scope. This adds no requirement for the old lineage/clean-source gates. The source diagnostic defect was repaired; the commit provides no diagnosis of a particular earlier failed production attempt.

## Notice it early

Fail one real prerequisite at a time and confirm the wrapper identifies it before creating a result or starting the guest. Separately confirm that KVM actually starts and the intended guest ran before reporting compiler/verifier outcomes. Preserve preparation stderr when an attempt fails; a fixture that substitutes `/dev/null` tests ordering, not KVM availability. [Historical fixture](https://github.com/eunomia-bpf/ebpfos/blob/5e298759cf254305bec838bd6b6ed7b660d33810/tests/selfhost-successor-stage-preconditions/check.sh).

## Related lessons

[Undiagnosed initramfs preparation failure](undiagnosed-initramfs-preparation-failure.md), [QMP transport failure](qmp-transport-failure-masked-guest-outcome.md), [guest versus QEMU outcomes](qemu-exit-ignored-after-success-markers.md).

2026-10-19 native-default control recurrence: a direct diagnostic call to
`runtime.link.pipeline.guest` omits the standard product bootstrap
`mkdir -p /tmp`. Both SQLite harness binaries return6 before worker readiness
after all preceding mapping controls pass. The saved staging lacks `/tmp`,
where their generated SQL scripts are opened. The [failed boot, corrected
control and query/checksum comparisons](../../experiments/eval/sqlite-scan-heavy-agent-20261019/analysis.md)
retain the result: the same binaries pass after using that bootstrap step.
Bare guest transport does not supply the full runtime launch environment; do
not classify the missing directory as a verifier or application regression. The [October24 text-page clock refusal](../archive/experiments/rt-linking/last-pgd-wrap-20261024/analysis.md) occurs before that bootstrap can run, so its exporter also loses `/tmp`. Creating the directory in the shared guest staging preserves the refused-clock archive and its real calibration messages; both exporter controls pass.
