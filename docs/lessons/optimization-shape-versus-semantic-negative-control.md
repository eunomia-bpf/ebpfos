# Inlining broke a shape assertion while preserving its safety discriminator

A test that requires an intermediate call to remain can fail after valid inlining even when the intended negative safety property is still enforced. Treating that shape failure as a semantic regression misdiagnoses the compiler.

## What happened

The [September 19 raw contract record](https://github.com/eunomia-bpf/ebpfos/blob/5123cb1e/results/b82bb75-negative-contract-20260919/README.md) captured the exact failing assertRegex: transformed reject_stack_pointer_identity no longer called pointer_bucket. The next assertion, requiring no ebpfos.identity in that stack-derived case, passed. The full transformed module contained zero pointer_bucket definitions; the non-stack consume_inode still received identity while the stack case did not. Captured IR and the documented unittest command are under `results/b82bb75-negative-contract-20260919/`. These are host compiler/test observations, not new stock admissions or runtime pointer authority.

## Root cause

The failing predicate checked the presence of an intermediate call after optimization rather than the forbidden identity-minting result. The raw record directly distinguishes the broken shape assertion from the still-working semantic discriminator.

## Options and trade-offs

Pinning a particular IR shape is easy but brittle under legitimate optimization. Checking the actual forbidden effect and a discriminating positive counterpart requires precise semantic expectations and avoids rejecting valid inlining. Removing the entire negative test would lose real safety coverage. Source calls may inline if Linux values/effects remain faithful; stock verification of the emitted program remains independently required. This test failure supplied no performance result and no evidence that stack-derived pointers became authorized.

## Decision and rule location

The record diagnosed the shape assertion; it does not report a completed test-suite repair. [Design Compilation and P3/P4](../design.md) owns faithful lowering and safe actual effects; [AGENTS.md Safety invariant](../../AGENTS.md) owns honest failures. The historical exact assertion’s final repair is unrecorded in this evidence.

## Notice it early

When optimization changes a test’s call/body shape, inspect the forbidden effect in both negative and positive cases before classifying the failure. Keep LLVM validity, semantic discrimination and stock admission separate.
