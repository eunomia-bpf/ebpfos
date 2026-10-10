# The filesystem check searched a header-shaped string in data rows

A table parser can reject the correct mounted filesystem by searching for its column heading beside the value. Human-readable header layout is not the record format of each data row.

## What happened

The August 1 [semantic-continuation implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-implementation-review.md), V3 Result Review Status, records all guest semantic/engagement/cleanup checks passing but host finalization failing. It searched for FSTYPE ext4 and FSTYPE tmpfs; captured findmnt data placed the filesystem type in column three after target and source. The [preflight-v3 record](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-08-01-semantic-continuation-preflight-v3.md) retains the failed immutable root. The corrected predicates were validated against both captured tables; review admitted a separate formal run without relabeling the preflight.

## Root cause

The check treated a presentation header as a repeated data field. The record identifies the first failing ext4 grep and the actual column position.

## Options and trade-offs

Use explicit output columns or structured findmnt output and parse the intended field, at small reporting effort. Fixed-column parsing works for a frozen invocation but needs that actual command contract. Substring search can reject correct data or match the wrong mount. Rebooting does not fix a deterministic host parser. No Linux behavior, verifier acceptance or performance gain follows from this correction.

## Decision and rule location

[AGENTS.md Execution evidence and Rule hygiene](../../AGENTS.md) owns factual bounded review; [design Measurement](../design.md) owns independent semantic outcomes. The historical host predicate read the actual filesystem field and preserved the failed preflight status.

## Notice it early

Run the exact parser on saved command output with headers and data. Distinguish observer failure after a completed guest from a guest filesystem fault.
