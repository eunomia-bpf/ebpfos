# A reduced reproducer omitted the provenance relation machinery

A small fixture that reproduces a call shape may still omit the analysis inputs needed to run the real pass. Its own early abort cannot establish the original failure or replace the full regression input.

## What happened

The [September 19 contract record](https://github.com/eunomia-bpf/ebpfos/blob/5123cb1e/results/b82bb75-negative-contract-20260919/README.md) retained an eight-function minimal_repro.ll with pointer_bucket called on both local and object pointers. Running the provenance pass on it aborted with “eBPFOS projected provenance relation must be unique”: the fixture lacked relation machinery supplied by the real test. The record explicitly kept it as a shape reference, not a runnable gate; transformed.full.ll and the intercepted failing assertion supplied the actual diagnostic evidence at `results/b82bb75-negative-contract-20260919/`. No KVM or successful minimal regression is claimed.

## Root cause

The minimized input retained the superficial call pattern but omitted pass-required relation facts. The report directly identifies this omission; it does not establish that the production pass rejected a valid complete relation.

## Options and trade-offs

A smaller input is easier to inspect and cheaper to run, but must preserve the specific prerequisites and reproduce the same stopping condition. Keeping the full real fixture costs reading/test effort and preserves those dependencies. Disabling the uniqueness requirement merely to run the reduced input would change the diagnosed subject and could conceal ambiguity; no verifier weakening or private proof is appropriate. The archived projection machinery is retired, while compiler tests still need actual source contracts. No speed result follows.

## Decision and rule location

The reduced file remained explicitly non-runnable diagnostic evidence. [AGENTS.md Execution evidence](../../AGENTS.md) and [Design Measurement](../design.md) own actual tested inputs and failure scope. No completed standalone reproducer is established by this record.

## Notice it early

Run the reduced input through the same pass and require the same failure stage before replacing the full case. Retain required metadata, relations and dependencies, and label a shape reference when it cannot reproduce execution.
