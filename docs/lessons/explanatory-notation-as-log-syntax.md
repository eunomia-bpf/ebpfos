# Explanatory brackets were mistaken for literal log syntax

A parser based on a prose example can reject real producer output when notation is mistaken for bytes. An apparently strict parser is useful only if its contract matches the actual producer.

## What happened

The July 29 [Spindle plan’s implementation correction](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-spindle-hpc-staging-experiment-plan.md) replaces Adding <local>, <global>, index=<n> with the actual level-3 record prefix add_global_name - Adding LOCAL, GLOBAL, index=N. The angle brackets were explanatory notation. The corrected adapter parsed the real prefix and comma delimiters and required a spindlens-file local object; the 47-object inventory and mapping fields were unchanged. This is a recorded source-contract correction, not evidence that a particular KVM attempt failed solely on bracket parsing.

## Root cause

The human-readable placeholder notation was confused with the machine log grammar; the plan directly states that distinction.

## Options and trade-offs

Parsing the actual frozen producer format costs small source-inspection effort and preserves mapping meaning. Accepting arbitrary near matches is easier but can attribute another log record. Changing producer output alters external source and needs disclosed adaptation. Structured output would reduce parsing ambiguity but requires upstream work. No stock-verifier or performance result follows; today’s diagnostics must describe actual compiler/kernel outputs.

## Decision and rule location

The historical adapter used the producer’s actual record grammar. [Design Measurement](../design.md) and [AGENTS.md Execution evidence](../../AGENTS.md) own real inputs and bounded claims.

## Notice it early

Compare the producer’s formatting statement and a real raw record before writing the parser. Keep placeholder notation outside the literal prefix.
