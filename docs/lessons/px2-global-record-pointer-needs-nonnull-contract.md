# A nonnull caller did not make the ordinary global pointer nonnull

An ordinary independently verified record-pointer parameter includes null.
Stock BTF can express a nonnull argument without adding executable checks, when
that contract follows from the actual source calls.

## What happened

The [one-visit pointer prototype](../../experiments/proto/bpf-record-pointer-nonnull/README.md)
removed the caller loop that exhausted work in the bound-40 predecessor.
Canonical stock Linux 7.1.8 #10 in one-vCPU KVM reached independent global
verification and rejected the first record read with `R3 invalid mem access
'mem_or_null'`. It processed 20 aggregate instructions with two total/peak states.
The otherwise identical global carrying `arg:nonnull` admitted at 3,909
instructions, 74 total/peak states; static admitted at 3,936/77. The accepted
programs matched 64 zero/one-visit cases combined, and all three native forms matched
96; only targets 0 and 7 executed. Raw is compressed under
`results/proto-bpf-record-pointer-nonnull-20261010/`; the report and adjacent CSV
retain complete failure messages, BTF tags, code and execution extracts.

## Cause and limits

The caller supplies a valid map-value address, but independent global checking
starts from its own BTF contract: generic 24-byte memory which may be null.
The stock declaration tag removes nullability from that contract; the caller
must satisfy it. Both global dispatchers have equal unlinked instruction bytes
and relocations; caller bytes also match, with different target names. This
pair isolates metadata rather than a runtime null branch. Const/volatile
qualifiers alone supplied no nonnull promise. No field ownership or native
object lifetime contract was tested.

## Trade-offs and notice it early

A source-justified nonnull contract permits this read under stock rules without
runtime cost in emitted instructions. It cannot be applied indiscriminately to
Linux functions with nullable inputs; source behavior and every call need their
actual contracts. Static compilation admits this fixture after specialization,
so it is not an identical physical-interface control. Do not confuse its
success with global pointer-contract transport. The failed and admitted work
counts are not two completed proofs, and no cycles or WK gains are measured.

## Rule location and related lessons

[Design compilation and verification](../design.md) and [AGENTS.md](../../AGENTS.md)
own source equality and unchanged stock semantics.
[Caller work failed first at bound 40](px2-global-record-pointer-caller-exhausts-work.md),
[global scalar bounds](px2-global-loop-caller-bounds.md),
[static specialization and BTF](px2-static-record-specialization-retains-pointer-btf.md).
