# The worker I/O probe ran before nginx started

A worker-specific probe cannot test the intended process before it has been spawned and discovered. A correctly written check at the wrong lifecycle point becomes a guaranteed setup failure.

## What happened

The July 28 [service V2 implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-implementation-review.md), round 2, found the new temporary-body I/O probe before nginx spawn and worker discovery. It therefore could only fail. Round 3 moved it after the state established master and worker PIDs, served body and configuration identity. The worker then had to create a retained 64 KiB request-body file with the expected size and effective UID. This was repaired before the admitted real preflight; no guest failure is attributed to the old placement.

## Root cause

The added probe depended on process/readiness state not yet established at its call site. The reviewer gives the direct ordering diagnosis.

## Options and trade-offs

Place the probe after its actual prerequisites, with small sequencing effort and the same source behavior. A host permission check is cheaper but does not exercise nginx worker I/O. Starting nginx earlier changes which setup the state observes and needs consistent timing. These choices preserve the OS process/credential contract; verifier admission is separate and no service performance result follows from review.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual observed stages and bounded scope. The historical runner sequenced the worker probe after readiness. [Service reload evidence](service-response-without-reload-evidence.md) records the separate need to identify the right worker generation.

## Notice it early

List the process and state each probe requires. Verify the actual PID, credentials and readiness before interpreting its result, and keep probe failures distinct from application failures.
