# The first-after-update sample followed an earlier state probe

A sample labeled first after grant or revoke is not the first operation when an earlier correctness probe already accessed the updated view. It can miss immediate visibility and warm state before the named observation.

## What happened

The [August 1 portal RQ2 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-rq2-official-xdg-portal-implementation-review.md), round 2, found first-after-grant and first-after-revoke rows followed the older five-state observation. RQ2 mode was repaired to execute the dedicated visible/hidden oracle first, then retain the older state row. Later preflight 3 observed immediate grant/revoke agreement but remained invalid for the separate thread-resource failure. No throughput or latency conclusion follows from the ordering repair.

## Root cause

The combined runner reused a pre-existing correctness sequence without preserving the temporal boundary asserted by the new measurement label.

## Options and trade-offs

Place the actual intended first operation immediately after acknowledgment, at small control-flow effort, and retain later checks as distinct observations. Polling or discarding an initial mismatch changes immediate visibility into eventual visibility. Keeping only a later warmed result supports a narrower claim. Today’s compiled Linux must preserve acknowledged state transitions; stock safety admission does not establish their timing or atomicity. No performance improvement was measured by the plan repair.

## Decision and rule location

The historical runner ordered its immediate oracle before the old state observation. [Design Execution and Measurement](../../docs/design.md), [AGENTS.md Execution evidence](../../AGENTS.md) and [protocol phase state](protocol-oracle-phase-state.md) own the actual transition boundary.

## Notice it early

List every operation between acknowledgment and the claimed first sample, including setup, stat, enumeration and counter probes. Preserve the first observed outcome without retries.
