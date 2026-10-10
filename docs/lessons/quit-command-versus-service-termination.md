# A successful quit command did not establish service termination

A successful command that requests shutdown does not prove that the service has exited or released its listener. The command’s acknowledgment and completed OS effects are distinct observations.

## What happened

The [June 14 nginx health review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-14-w2-nginx-real-app-health-oracle-review.md) found the attached_nginx_quit success text saying the daemon stopped cleanly, although the fixture only checked nginx -s quit’s exit code. The repair narrowed the text to quit command succeeded and retained PID/socket disappearance as unexecuted follow-up work. The rerun `results/phase1/20260614T-workloads-git-ceiling/w2-nginx-real.jsonl` reported successful start, health and quit command with zero failures. The review did not establish an actually leaked daemon or listener.

The July 28 [service-rotation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-implementation-review.md) adds a converse hazard: an already exited or zombie master could be reaped after SIGQUIT and mistaken for successful graceful shutdown. Cleanup now checks waitpid WNOHANG first and treats early master exit as failure even with zero status. The [V2 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-implementation-review.md) additionally required checked SIGKILL and waitpid before deleting runtime state or detaching policy. The separate [FxMark readdir review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-implementation-review.md) required kill/reap when both unmount methods fail. These are source-review lifecycle hazards and repairs, not claims of actual leaked or prematurely exited guests.

The [July 30 portal source-oracle review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-application-file-sharing-source-oracle-rq1-implementation-review.md) found abnormal service exits recorded but accepted. The controller and independent finalizer were changed to accept only zero exit or the controller’s expected SIGTERM, using both raw process-exit records. Synthetic positive/negative rows checked the predicate before KVM. This establishes a source-review acceptance defect, not an observed portal crash. Recording termination without judging its status is insufficient; normal initiated shutdown and unexpected death have different meanings.

## Root cause

The description promoted a successful shutdown request to completed process/resource teardown. The review directly identifies the missing observation.

## Options and trade-offs

Narrowing the claim costs little and honestly describes the existing fixture. Waiting for actual process/listener termination adds bounded synchronization and handles asynchronous shutdown, but must observe the right instance and retain failures. Arbitrary sleeps provide no reliable completion evidence and distort cleanup timing. Faithful compiled Linux must preserve process and resource lifetime effects; command success supplies neither those effects nor stock admission. Performance intervals must state whether shutdown completion is included.

## Decision and rule location

The historical review repaired the wording without claiming the missing teardown check ran. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement/P4](../design.md) own actual observed effects.

## Notice it early

Identify whether a command requests an effect or completes it. Observe the claimed terminal state when it matters, and keep that result separate from the launcher’s exit status.
