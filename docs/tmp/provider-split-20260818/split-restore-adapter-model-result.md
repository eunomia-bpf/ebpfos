# Split restore adapter model result

Date: 2026-08-21

## Scope and claim

This slice closes the formal obligation left by split restore rollback.  The
bounded `ProviderSplit` model now cold-seals a concrete v1 checkpoint and
restores it through one signed, digest-bound v1-to-v2 state adapter into a
fresh reader/writer pair whose component digests differ from the sealed pair.
The adapter transition preserves the stable object and append history, cannot
amplify role authority, and linearizes only at the existing atomic graph
publication.

This is bounded model evidence.  It is not a generated adapter, a kernel ABI,
a real byte-layout conversion, KVM correspondence, durable checkpointing, or a
whole-OS replacement claim.

## Model correspondence

`ProviderSplit.tla` now distinguishes the concrete checkpoint encoding from
the abstract file state:

```text
checkpointConcrete = EncodeV1(checkpointImage)
restoreConcrete    = MuV1ToV2(checkpointConcrete)
AlphaV1(checkpointConcrete) = AlphaV2(restoreConcrete)
```

The bounded encoding is a schema tag plus the append payload.  This is enough
to make wrong-schema observations distinct without pretending that the model
executes the future byte adapter.  The canonical `RestoreTransition` binds:

- the `split_v1_to_v2` adapter identity, its expected digest, and a signature
  witness;
- the v1 checkpoint reader/writer digests and distinct v2 target digests;
- v1 source and v2 target schemas;
- exact read-only and append-only target role authority; and
- both target map mutations and both route publications to one epoch-three
  transition that stutters in `AbstractTraceSpec`.

Four independent invalid-package actions reject a bad adapter digest, missing
signature, wrong target schema, or authority-amplifying target while the route
remains checkpointed and `restoreMapsMutated = {}`.  A later valid transition
may still consume the same checkpoint.

## Falsifiability

Five false-invariant witnesses are now required.  The original split,
reader-repair, checkpoint/restore, and invalid-record witnesses remain
reachable.  The new witness reaches all four adapter-package rejections before
either target map changes:

```text
PROVIDER_SPLIT_WITNESS_REACHED bad_adapter_digest_rejected=1 unsigned_adapter_rejected=1 wrong_schema_rejected=1 authority_amplification_rejected=1 target_maps_mutated=0 3069 states generated, 1793 distinct states found, 798 states left on queue.
```

Four new executable mutants remove the corresponding premises and fail their
named semantic invariants:

```text
ProviderSplitMutantWrongAdapterDigest -> AdapterBindingExact
ProviderSplitMutantUnsignedAdapter -> AdapterBindingExact
ProviderSplitMutantWrongTargetSchema -> RestoreAdapterRefines
ProviderSplitMutantRestoreAuthorityAmplification -> RestoreAuthorityConserved
```

Together with the existing 20 mutants, the focused gate reports:

```text
PROVIDER_SPLIT_MUTANTS_PASS all twenty-four removed premises were rejected
```

## Validation

The focused ProviderSplit check, action coverage, five reachability witnesses,
and all 24 mutants passed.  TLC 2.19 exhaustively checked the canonical
two-write, one-call, three-epoch bound, `AbstractTraceSpec`, and all 28
configured invariants:

```text
Model checking completed. No error has been found.
66531 states generated, 30500 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 20.
```

Selected canonical successor counts were:

```text
<SealCheckpoint ...>: 196:196
<RejectInvalidRestore ...>: 196:3136
<RejectTransitionInput ...>: 5880:12544
<RestoreTransition ...>: 3840:6272
```

Repository-wide `make formal-check` also passed: `EpochReplace` at
4,219/2,620 states and depth 20, `StreamingCatchup` at 3,453/2,025 and depth
22, `RecoveryAdmission` at 50,628/26,052 and depth 27, and `ProviderSplit` at
66,531/30,500 and depth 20.

No KVM run was made for this slice because only TLA+, model configurations,
formal gate scripts, and documentation changed.  It cannot affect the
canonical executable path, and no runtime adapter claim is made.

## Boundary and next step

The model's v2 encoding changes a schema tag while retaining a bounded logical
payload; it does not establish a byte-level `mu`, cryptographic verification,
kernel memory ordering, verifier safety, map import, rollback after private
adapter execution, or application continuity.

The next narrow implementation obligation starts at the existing package
compiler rather than at a new kernel tree.  Extend
`contracts/schema/runtime-admission-policy.schema.json`,
`contracts/policy/file-provider-runtime-fault-test.json`, and
`tools/component-gen/component_gen.py` with one deterministic
`split-v1-to-v2` adapter record that binds the sealed reader/writer content
digests, source/target runtime schema hashes, target role digests, exact
`file.migrate` authority, and a bounded conversion program.  Materialize it as
a trusted package file and detached-signature request.  Add offline mutants
that alter the adapter digest, target schema, and target capability mask and
require rejection before any map image is emitted.  Only after that compiler
gate is fail-closed should the kernel checkpoint ABI accept and execute the
record, followed by the positive and rollback KVM paths.
