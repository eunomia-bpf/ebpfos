# eBPFOS idle rule misapplied to an active investigation

- Status: prompt correction deployed; BusyBox acceptance remains open

## Evidence

The project report at 15:05Z stated a Qwen attempt was ended at 14:40Z after
28 minutes and 21 read-only tools with no code/test result. Session/logs remain.
assistant then delivered constructor work and continues source-root/runtime-binding
implementation; there is no final BusyBox/KVM PASS.

## Cause and contributing process failure

The stated stop rationale equated prolonged investigation with an execution
failure. The Flux prompt mentioned ten idle minutes but omitted the approved
condition that no Agent or build/test process is working. This could contribute
to the misinterpretation; it is not proven to be the sole cause.

## Configuration audit

Restore the missing no-active-work condition and clarify that elapsed time,
tool count or absent patch alone do not authorize interrupting an active Agent.
The user-approved idle trigger and all runtime settings remain unchanged.
The dated active-work-continuation decision owns this prompt correction.

## Impact

One reported local investigation was interrupted. Its state was retained and
the current implementation is active; do not recreate or restart it merely to
apply this correction. Earlier completed project commits remain valid evidence.

## Validation and rollback

Owner: assistant task 01a08369-bf6c-7ef2-8a47-16e2001df254. No temporary daemon,
scheduler or new recovery Agent is introduced. Validate IaC/render/live prompt,
then subsequent normal adoption. Preserve current work and report actual
BusyBox evidence separately from prompt configuration or helper-test success.

## Latest execution evidence

Commit 237a7d76 is pushed and Flux applied; the live CronJob contains the
correct no-active-work condition. At 15:39Z the active assistant request ended
with the platform's possible-cybersecurity-risk rejection. This is separate
from the earlier time-only interruption and is not a BusyBox test result.
The existing runner automatically entered its native fallback, session
ses_f7b1a0147ffe0nu5u2zV0qgNli. At 15:45Z it was reading the existing LLVM
pass and integration changes. No additional recovery Agent was started.
Do not represent fallback activity as clearance of the platform rejection,
or rephrase/reroute a request to evade that check. Preserve legitimate
compiler work and independently verify actual safety and BusyBox receipts.
