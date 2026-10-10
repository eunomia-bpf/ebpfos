# A probe setup error could satisfy the expected syscall errno

A missing-path probe is invalid if it fails before performing the pathname operation. Using one errno field for credentials, cgroup movement and the syscall can make setup ENOENT look like the required absence.

## What happened

The August 7 [Spindle entry-absence oracle](https://github.com/eunomia-bpf/ebpfos/blob/c764e37d/docs/tmp/2026-08-07-spindle-rq2-entry-absence-oracle.md) records a follow-up review finding setup and operation errors encoded in one integer. The probe moved cgroup and dropped uid/gid before fstatat; an early setup ENOENT could be accepted as pathname absence. The repair transported setup status separately and required successful setup plus observed syscall ENOENT. Host builds and twelve analyzer checks admitted a later fresh preflight; no executed false-success probe is claimed by that review.

## Root cause

The raw interface collapsed operations from different stages into the same result domain. Matching the expected number could not identify which operation produced it.

## Options and trade-offs

Separate stage status and operation return/errno, with modest reporting and transport effort. A single aggregate error is useful for overall failure but insufficient for a negative semantic oracle. Probing as root avoids credential setup while changing the permission subject. Accepting setup failures weakens evidence; stock verifier admission does not prove a user-level syscall was attempted and no performance benefit follows from clearer errors.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns honest observed operations; [design Verification and Measurement](../design.md) separates safety, Linux behavior and performance.The historical child protocol separated setup from operation. [Child failure attribution](aggregate-child-error-hid-failure-stage.md) records the related loss of diagnostic stage.

## Notice it early

Inject the expected errno at every pre-operation setup stage. Require those cases to fail the probe and retain evidence that the intended syscall actually executed.
