# A scalar lookup in tuple keys produced a false negative

A diagnostic can deny that a transformation affected an instruction merely because it compares the wrong key shape. The resulting explanation can send compiler work in the wrong direction.

## What happened

On 2026-09-18 [commit f44532ec](https://github.com/eunomia-bpf/ebpfos/commit/f44532ec) withdrew a claim that widened pointer-cast selection missed instruction 134051. The test compared an integer with a set of (index, register) tuples and was always false. Correct comparison found 7,716 added casts, including that site. The correction explicitly left the semantic suitability of those casts open; the new count was no authority or stock-admission proof.

## Root cause

The observer queried a different domain from the measured set; the transformation did run at the questioned site.

## Options and trade-offs

A quick membership check is cheap but needs the real key type. Recomputing the exact emitted set and preserving index/register fields costs modest report effort and diagnoses this observed bug. Shipping every newly selected cast risks changing Linux addresses and verifier meaning. Today’s faithful LLVM path must establish source semantics independently of a positive membership test; no performance was measured.

## Decision and rule location

[AGENTS.md honest evidence](../../AGENTS.md), [design Measurement/P4](../design.md), [address representation substitution](address-representation-substitution.md). The diagnostic bug was corrected; broad arena casting is retired.

## Notice it early

Use a known-present key as a positive control and print the exact tuple for the questioned site. Separate “selected” from “sound”.
