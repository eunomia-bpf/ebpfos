# Forked children updated private error counters

A child can record a real output failure while the parent still sees zero errors. Ordinary process memory becomes private after fork, so a shared-looking variable is not a process-shared accounting channel.

## What happened

The July 31 [target-lifetime implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-concurrent-target-lifetime-implementation-review.md) found that child output failures could disappear through fork copy-on-write. Event sequence, operation sequence and failure count moved to shared anonymous memory. The analyzer separately rebuilt reader counts from paired raw events and compared them with summaries. The record reports host compilation and analyzer checks; this finding was repaired before KVM admission, with no executed false-success guest claimed.

## Root cause

Fork gave child and parent separate copies of the accounting state. The review explicitly identifies copy-on-write; reconstructing counts also addressed summary reconciliation.

## Options and trade-offs

Process-shared state preserves immediate error visibility at modest synchronization effort. A pipe or child exit status can carry failure without shared writable memory, but must handle incomplete output and every child. Reconstructing raw events independently catches missing observations at analysis cost. These choices preserve the intended Linux process semantics and change no stock verifier contract; no performance gain follows from repaired accounting.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own honest bounded observations. The historical runner used shared memory and raw-event reconciliation. Full compiled execution remains separate from these host checks.

## Notice it early

Inject an output failure in the child after fork and inspect the parent verdict. Check sequence uniqueness across processes and account for failed writes that leave no parseable row.
