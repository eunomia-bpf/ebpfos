# A nonnull contract did not reduce this loop caller's verification work

A stock contract sufficient for an isolated callee read did not rescue the
caller loop that must verify before that callee.

## What happened

The [bound-40 nonnull prototype](../../experiments/proto/bpf-loop-record-nonnull-work/README.md)
compared ordinary global, nonnull global and static record dispatch. Canonical
stock Linux 7.1.8 #10 in one-vCPU KVM rejected both globals at caller slot 28
with 1,000,001 processed instructions, 38,628 total/215 peak states and maximum
27 states per instruction. Their aggregate counters and failure tails are
exactly equal. Neither reaches independent dispatcher validation. Static admits
at 889,951 instructions, 42,774 total/1,741 peak states, and matches 656 bounded
BPF cases; all three native forms match 1,968. Compressed raw:
`results/proto-bpf-loop-record-nonnull-work-20261010/`; the analysis and adjacent
CSV retain verdicts, failure states, controls, code/BTF and execution extracts.

## Cause and limits

The one-visit prototype reached a nullable-memory rejection in the callee and
admitted with stock `arg:nonnull`. Restoring forty permitted visits instead
exhausts caller work first, despite that tag. Current dispatcher instruction
bytes and relocations match in all forms; caller bytes also match, with
linkage-specific call names. All three optimized definitions retain a pointer
parameter, so the static control has no one-visit constant specialization.
The measured absence of a tag benefit is limited to this caller and bounds;
a particular pruning cause is not established by the retained trace.

## Trade-offs and notice it early

Expressing a source-justified nonnull contract adds no instructions here and
supports a later global read, but changes no verifier budget and supplies no
loop summary. Static caller context admits this fixture with substantial work.
Smaller callers can measure where global checking completes, at the cost of
another scoped experiment; scalar addressing changes the physical interface
and needs a separate source-equality argument. These alternatives provide no
measured cycle benefit or general Linux/WK admission gain. Identify the first
failing phase before treating a callee contract as the remaining problem;
failed prefixes and completed verification are different work measurements.

## Rule location and related lessons

[Design compilation and verification](../design.md) and [AGENTS.md](../../AGENTS.md)
own unchanged stock checking and faithful source lowering.
[Isolated nonnull record admission](px2-global-record-pointer-needs-nonnull-contract.md),
[caller work failed first](px2-global-record-pointer-caller-exhausts-work.md),
[static specialization and BTF](px2-static-record-specialization-retains-pointer-btf.md).
