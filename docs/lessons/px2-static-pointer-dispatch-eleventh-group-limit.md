# Static record-pointer dispatch exhausts work at the eleventh group

## What happened

The [bounds 41–44 prototype](../../experiments/proto/bpf-loop-record-static-eleventh-group/README.md)
ran four static pointer-dispatch entries on stock Linux 7.1.8 #10 in one-vCPU
KVM. Bounds 41, 42 and 43 admitted with identical aggregate counters:
889,951 processed instructions, 42,774 total states, 1,741 peak states and
maximum 60 states/instruction. Bound 44 failed at 1,000,001 processed
instructions, 47,539 total states, 1,701 peak states and maximum 67.
All 2,064 admitted BPF and 2,784 native cases matched the bounded oracle.
Raw is compressed under
`results/proto-bpf-loop-record-static-eleventh-group-20261010/`; the report
and adjacent CSVs retain verdicts, failure excerpts, code, signatures and checks.

## Cause and limits

Allowing eleven full four-visit groups crosses the observed 43/44 admission
boundary. Only two guard immediate bytes differ, with equal entry relocations
and identical dispatcher bytes/relocations. All four dispatchers retain their
one physical record-pointer argument and static BTF linkage. Caller frames
remain 40 bytes; dispatcher frames remain zero. Historical bound 40 matches
the completed 41–43 counters. The aggregate plateau does not reveal the
verifier's detailed pruning behavior or establish monotonicity in general.

The complete 130,762-byte failure log stops inside the static dispatcher at
slot 174 calling global `inline_rec2`, after entering from caller slot 47 with
record index 20 and selecting target 2. It reports stock work exhaustion,
without an invalid-memory diagnostic. Static dispatch is checked in caller
context. The opening `UNKNOWN` prototype diagnostic is not the final failure.
Successful logs retain aggregates rather than detailed successful traces.
Bound 44 is a stopped prefix, not a full verification cost; its lower peak
state count does not indicate a cheaper completed verification.

## Trade-offs and notice it early

Inspect processed work and the reached verification stage as well as generated
size, stack and state peaks. Static factoring can still make finite loops
exceed stock work. A natural pointer interface admitted the same measured
43 endpoint and failed the same 44 endpoint as the
[preceding scalar-index fixture](px2-static-dispatch-hits-work-limit-at-eleventh-group.md);
it did not remove this full-group boundary. Bounded-step execution and its
cost remain to be measured. No cycles, intermediate-write/fault/concurrency
proof, Linux lowering, lane-U decision or WK admission gain follows.

## Rule location

Faithful compilation, termination and unchanged stock budgets remain in
[design](../design.md) and [AGENTS.md](../../AGENTS.md).
[The pointer form admitted the ninth group](px2-static-pointer-dispatch-admits-ninth-group.md);
[nonnull global contracts did not reduce caller work](px2-nonnull-contract-does-not-reduce-caller-work.md).
