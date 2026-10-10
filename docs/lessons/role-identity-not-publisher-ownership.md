# Matching roles did not identify the publisher owning live FDs

A role number or equal program bytes identifies what can be called, not who holds the live resources. A loader cannot infer permission to replace another publisher’s resources from those values.

## What happened

On 2026-09-23 [commit afea7fc4](https://github.com/eunomia-bpf/ebpfos/commit/afea7fc4) allowed republication when role counts and IDs matched the existing root. Three minutes later [commit 14294361](https://github.com/eunomia-bpf/ebpfos/commit/14294361) withdrew it: another publisher could own the same roles with different live program FDs, and equal tags/digests also failed to identify that owner. The loader returned to initial publication only instead of inventing an identity gate.

## Root cause

The first change confused dispatch identity with resource ownership; the correction explicitly identifies the counterexample.

## Options and trade-offs

Blind republication is convenient but can drop another owner’s live FDs. Refusing a nonempty root safely restricts a bootstrap-only loader. A real compiled replacement protocol must use actual held resources, drain and atomic publication; it requires runtime effort while preserving Linux state. Extra self-declared hashes do not prove ownership, affect stock admission or establish performance.

## Decision and rule location

[Design component ownership and replacement](../design.md) owns real resource holders; [AGENTS.md](../../AGENTS.md) rejects checks without a safety property. The historical initial-loader defect was closed; general compiled replacement remains open.

## Notice it early

Test two independent publishers using the same role IDs and identical bytes. Follow FD ownership and the publication/drain lifetime rather than label equality.
