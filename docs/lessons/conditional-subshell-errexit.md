# A conditional subshell suppressed Bash failure exit

A script can enable set -e yet continue past a failed command when its subshell is evaluated as the condition of an OR list. Appending a failure handler can change execution inside the entire subshell.

## What happened

The July 31 [review and repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-concurrent-target-lifetime-implementation-review.md) records a host failure injection catching set -e suppression when a post-start subshell appeared on the left of ||. The corrected matrix stopped at a missing image before creating a boot directory and marked the still-running root failed at host-boot-matrix. This was a host orchestration check, not a new guest result or evidence of kernel failure.

## Root cause

Bash conditional evaluation disabled the relied-on automatic failure exit within the subshell; capturing the final status alone could miss an earlier failure followed by success.

## Options and trade-offs

Explicitly propagate each stage status or arrange the subshell outside the conditional context, with modest shell maintenance. Relying on set -e alone is shorter but fragile under wrappers. A Python orchestration driver can express status flow directly at additional migration effort; product compilation remains C++. This repair changes neither Linux semantics nor stock admission and supplies no timing result.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own honest bounded observations. The historical host matrix repaired its status handling; no extra product admission condition follows.

## Notice it early

Exercise an early failing command followed by a successful command through the actual wrapper. Verify that dependent stages do not execute and that the raw failure names the first failing stage.
