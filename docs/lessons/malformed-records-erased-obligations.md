# Dropping malformed records turned missing calls into a success claim

An invalid metadata record must not disappear from the denominator of an execution claim. Otherwise zero unresolved sites can mean failed parsing rather than a complete program.

## What happened

On 2026-09-24 [commit c2049089](https://github.com/eunomia-bpf/ebpfos/commit/c2049089) found classify silently skipping non-integer instruction records, shrinking projected calls to zero and licensing upstream_execution_claim_allowed. Negative indexes read the final instruction; Python booleans passed isinstance(int); malformed layout fields escaped as uncaught errors. The fix rejected these shapes with BindingError. Its scan found no malformed values in 2,017,695 retained relocation records and 390,434 layout entries, so no real artifact count changed.

## Root cause

The parser conflated invalid input with an absent obligation and relied on language integer/index behavior instead of the report’s coordinate domain.

## Options and trade-offs

Skipping records is convenient but invents completeness. Rejecting malformed records adds small orchestration effort and catches the observed reporting bug. Valid inlined sites must still be accepted according to their actual bytes. This protects claim honesty without adding a kernel provenance gate; it changes neither Linux semantics nor stock admission and establishes no speed result.

## Decision and rule location

[AGENTS.md check hygiene and execution evidence](../../AGENTS.md), [design Measurement](../design.md). The parser defect was repaired; retired reports do not establish current closure.

## Notice it early

Use negative, boolean, missing and nonnumeric indexes as controls. Preserve invalid-record failures separately from zero-count results.
