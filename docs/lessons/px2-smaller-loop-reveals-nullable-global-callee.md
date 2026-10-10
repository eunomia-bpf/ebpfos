# Reducing caller work revealed the independent nullable-pointer rejection

## What happened

The [bound-35 prototype](../../experiments/proto/bpf-loop-record-nullable-callee/README.md)
compared an ordinary global record pointer, the same interface with stock
`arg:nonnull`, and scalar-index dispatch. Canonical stock Linux 7.1.8 #10 in
one-vCPU KVM rejected the ordinary first callee read at 573,082 aggregate
processed instructions. The nonnull form admitted at 576,971; scalar admitted
at 6,283. All 1,152 admitted BPF cases and 1,728 native cases matched.
Raw is compressed under `results/proto-bpf-loop-record-nullable-callee-20261010/`;
report and adjacent CSV retain complete failure, contracts, code and checks.

## Cause and limits

The preceding ordinary bound-40 caller exhausted the million-instruction
work budget before independent callee checking. At 35, the complete failure
starts `Validating ordinary_record()`, gives the parameter as nullable generic
24-byte memory, and rejects its first count read at slot 151 with
`R3 invalid mem access 'mem_or_null'`. Caller checking has completed; its
successful detailed trace was discarded by stock level-one logging.
The aggregate failed-prefix count is not a two-instruction callee work count
or a completed proof. No per-function work attribution is available.

Ordinary/nonnull entry instruction bytes match, with relocations differing
only by dispatcher name. Their dispatcher bytes and relocations match.
Physical global pointer arguments, pointee layouts, const/volatile qualifiers
and returns match; only the tagged form promises nonnull. Reducing the bound
changes two guard immediate bytes against the ordinary bound-40 control,
with normalized relocation tuples matching. Known nonnull map-value callers
do not silently specialize an independent global pointer contract.

## Trade-offs and notice it early

A smaller test can reveal a second stock rejection previously hidden by a
first resource limit. Report the stage reached and complete diagnostic before
attributing failure to pointer validation. An otherwise identical tagged
control isolates the contract here without an executable null branch. Any
Linux use of that contract still requires source behavior and every call to
justify it; this fixture adds no annotation rule or product change.
The admitted tagged form still costs much more work than scalar addressing.
No cycles, pointer chains, field authority, object lifetime, Linux lowering,
lane-U decision or WK gain was measured. Bounded final snapshots establish no
intermediate-write, fault or concurrent equivalence proof.

## Rule location and related lessons

Faithful compilation and stock semantics stay in [design](../design.md) and
[AGENTS.md](../../AGENTS.md).
[Independent one-visit pointer contract](px2-global-record-pointer-needs-nonnull-contract.md),
[bound-40 caller work](px2-nonnull-contract-does-not-reduce-caller-work.md),
[adjacent remainder bounds](px2-record-pointer-remainders-keep-verifier-work.md).
