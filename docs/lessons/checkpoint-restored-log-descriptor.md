# Restoring a checkpoint also restored its raw-log descriptor

A checkpoint test can restore a file descriptor that points at the evidence log itself, making the logging arrangement affect the observed test result. Test failure attribution requires separating restored process state from the external observation sink.

## What happened

The [July 1 Sandlock reproduction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-branchfs-sandlock-workload-reproduction.md) records a redirected Sandlock core run with 270 passes and ten failures. A serial rerun using `tee` removed a checkpoint false failure caused by restoring a descriptor pointing at the raw log path, producing 271 passes and nine remaining UNIX-socket failures. Raw: `results/reproduction/2026-07-01-official-workloads/sandlock/sandlock-cargo-test-release.log` and `sandlock-core-integration-release-tee-serial.log`. The report does not credit these host tests as project KVM execution.

## Root cause

The restored descriptor and the test’s raw-output destination were the same resource. The report directly identifies that interaction; it does not establish every ordering or file-offset detail.

## Options and trade-offs

Keeping an external log consumer makes observation independent of restored descriptors, at modest orchestration effort. A serial diagnostic also changes scheduling, so retain both results and avoid attributing every change solely to logging. Modifying checkpoint semantics just to preserve the runner’s log would reduce Linux fidelity. These choices do not repair remaining deny failures, establish stock admission or prove speed.

## Decision and rule location

The report retained both attempts and separated the repaired false failure from the remaining negatives. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own honest observation and source semantics.

## Notice it early

Inspect whether stdout/stderr or retained logs are inside the state being checkpointed. Keep an external observer and identify which specific failure disappeared; do not overwrite the original evidence.
