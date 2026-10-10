# Retained requests were stranded by a stale reopening check

The native KVM [work-reopen-race prototype](../../experiments/proto/work-reopen-race/README.md)
checked a request FIFO empty, forced 64 requests to arrive while its work
item was still disabled, then enabled without scheduling. Every request
remained retained, but flushing ended with an idle work item and no delivery.
Four enable-first cases and eight cases reopening under the producer's FIFO
lock delivered all 768 requests exactly once. The locked cases covered
arrivals both before and after reopening. Raw evidence:
`results/px1-work-reopen-20261010a/console.log.gz`.

## Cause and trade-off

The empty check ceased to describe current state before scheduling was
reopened. Producers' enqueue attempts in that interval failed because the
work item was disabled. Enabling neither recreated those attempts nor
invalidated the saved empty decision. Independent request storage, established
by the [enqueue/request prototype](px1-work-enqueue-not-request.md), prevented
data loss but did not ensure forward progress.

Enabling before checking lets an arrival after the check schedule its own
invocation. Reopening and checking under the producer's lock creates a
single ordering point: earlier arrivals are visible to the runtime, later
arrivals can schedule. The latter costs a critical section, measured here
at 0.17–1.71 microseconds including timing overhead. These forced schedules
do not establish general liveness or interrupt-context suitability.

## Existing rule

[Design Safety](../design.md) owns coordinated effect rebinding and preserved
abstract state. This finding concerns the sequencing needed to resume
retained work; it adds no compiler rule or native product runtime. The
experiment held callback execution until all producers finished and retained
both code bodies throughout.
