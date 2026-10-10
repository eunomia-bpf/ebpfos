# The negative load oracle expected the wrong verifier errno

A rejected program does not necessarily return EPERM. A negative test that assumes one error code for every rejection can fail against its own intended verifier path and obscure the actual rejected operation.

## What happened

The July 28 [RQ3 boundary plan review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-agent-workspace-rq3-boundary-plan-review.md), round 2, found the plan expecting EPERM for both a read-only context write and an out-of-range action return. The modified namei_ext implementation instead propagated EACCES and EINVAL respectively. The plan was corrected before execution and required exact verifier evidence. This records that historical custom program type and load contract; it does not claim every stock verifier or libbpf API uses those errno values.

## Root cause

The plan used a generic denial expectation instead of the actual load path’s error contract. The reviewer identified both exact mismatches from implementation.

## Options and trade-offs

Check the real return, errno convention and raw verifier diagnostic for the named invalid operation, with small fixture effort. Accepting any failure can let packaging or relocation errors satisfy a verifier-negative test. Requiring a brittle exact diagnostic sentence may fail across versions without a semantic change. Narrow operation-specific checks retain rejection semantics while distinguishing setup failures. No verifier weakening, budget change or performance result follows from correcting an oracle.

## Decision and rule location

[AGENTS.md Safety invariant and Execution evidence](../../AGENTS.md) and [design Verification](../design.md) own unchanged stock admission and bounded evidence. The historical plan used its actual error codes. Current stock controls must name the real compiler, kernel and failure stage.

## Notice it early

Run the negative program through the actual load API and preserve its log. Separate failure before verifier invocation from the intended semantic rejection.
