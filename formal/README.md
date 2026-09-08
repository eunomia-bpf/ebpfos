# Bounded epoch-replacement safety model

## Shared typed component-graph publication core

### Rollback continuity correction (2026-09-08)

The earlier `Acquire` guard admitted calls only in staged/committed phases,
although rollback reopened the gate. Its old witness completed a pre-acquired
call and therefore did not cover a new operation after rollback. `Acquire` now
also accepts the rolled-back phase. The history set `postRollbackCalls` records
only calls acquired in that phase; the new continuity witness requires one of
those calls to complete on source instance 1 and the source epoch, with failed
candidate identities closed. This witness establishes reachability, not fairness
or eventual progress under every schedule.

TLC 2.19, release v1.7.4, checked the complete canonical three-role, two-call,
two-epoch, two-operation state space: 1,556 generated / 853 distinct states,
queue empty. All nine premise-removal configurations violate their expected
invariants; the three reachability witnesses reach their expected states.
Every canonical action has nonzero coverage. The same new witness with the old
Acquire guard exhausts 226 distinct states without reaching post-rollback work.
Raw logs for all configurations and the before comparison are retained in
`results/rollback-continuity-model-20260908/`.

These finite checks do not prove unbounded composition, liveness, kernel C,
LLVM transformations, the Linux verifier/JIT, hardware behavior or correspondence
with a complete BusyBox execution. RQ1's general theorem remains open.


`ComponentGraphPublish.tla` factors the publication protocol out of the file
reader/writer experiment.  `Roles` is a finite, nonempty parameter rather than
a pair of scalar route variables; the canonical and coverage configuration
instantiates reader, writer, and policy roles.  A graph is a total map from
each slot role to a binding record containing an independently checked role
type, contract type, imports, exports, concrete instance, and authority set.
The stable object identity and application abstract state are separate from
those replaceable bindings.

The smallest transaction is `Stage -> BeginPublication ->
RefreshAndRecheck -> CommitPublication`.  Calls acquired before `Begin` retain
the old binding and epoch and must complete while the gate is `draining`.
`RefreshAndRecheck` runs only after that set is empty and fixes the final
source Alpha state, operation count, source graph/epoch, sealed adapter, exact
target identities for every role, and per-role authority comparison.  The
unique linearization point is `CommitPublication`: one transition changes the
complete role-to-binding map and every role epoch, consumes every role grant,
increments the graph epoch once, preserves the abstract state, and reopens the
gate.  There is no modeled reply-copy step after it.

The alternative `RollbackPublication` is enabled at any point after the gate
closes and before commit, including before refresh.  It burns all grants,
preserves the source graph and epoch, and reopens the gate.  Old calls acquired
before engagement may still complete and advance abstract state and operation
counters, so the shared core deliberately does not freeze those file-specific
observations.  Candidate identities remain live until the separate
`CloseFailedCandidateIds` action;
similarly, replaced identities remain live until quiescence and explicit
`CloseRetiredOldIds`.  The checked invariants are general over the configured
role set:

- `TypedBindings` requires each binding's role type, contract type, imports,
  and exports to match its graph slot; a dedicated mutant installs a
  self-consistent but wrong target interface and is rejected;
- `AuthorityDoesNotAmplify` and `AuthorityUnionDoesNotGrow` are the pointwise
  and graph-wide capability-lattice conditions relative to delegated
  authority plus an explicit grant;
- `OperationEpochsAreWhole`, `NoMixedRoleEpoch`, and
  `AtomicAllRolePublication` prohibit split-epoch and partial-role commits;
- `ConcreteRefinesAbstract` requires every active role's Alpha image to equal
  the stable object's application-visible state;
- `PublicationRechecksExact` and `GateClosedBeforeCommit` constrain the
  pre-linearization drain and final comparison;
- `GrantLifecycleCoupled`, `ClaimedGrantsTerminate`,
  `EpochStrictlyMonotonic`, `RollbackIsExact`, and
  `CandidateLifetimeIsExplicit` define failure and user-FD ownership; and
- `RetirementAfterQuiescence` forbids destroying old identities with an
  acquired call.

Run its positive, action-coverage, two reachability-witness, and nine
premise-removal gates with:

```sh
./formal/check-component-graph-publish.sh \
  .build/tools/tla2tools.jar all
```

TLC 2.19 exhaustively checked the three-role canonical bounds on 2026-08-21:

```text
Model checking completed. No error has been found.
728 states generated, 445 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 10.
```

Action coverage exercised every transition.  The commit witness reaches a new
epoch call after all-role publication and old-ID close.  The early-rollback
witness burns before refresh, reopens the old graph, explicitly closes the
failed target IDs, and records a completed old call. That legacy predicate
does not order completion relative to rollback; the new continuity witness
above is required to establish a new post-rollback operation.  TLC reached those
witnesses after 234/155 and 131/89 generated/distinct states.  All nine
mutants failed for their named invariants; these include partial role
visibility, mixed epochs, authority-union growth, wrong
role/contract/interface binding, commit without recheck, premature reopen,
retirement before drain, partial grant consumption, and rollback graph
mutation.

Every formal runner supplies TLC an owner-specific temporary metadir and traps
its cleanup, so model checking cannot leave a persistent `formal/states`
directory in the worktree.

This remains a finite safety model.  It does not prove progress, the C locking
correspondence, hash/signature correctness, external side-effect rollback, or
composition across multiple objects or subsystems.  `ProviderSplit.tla`
continues to model the file-specific Alpha conversion and reader/writer state
protocol layered on this transaction core.

The kernel-enforced component-admission model and its standalone TLC gates are
documented in [`AdmissionREADME.md`](AdmissionREADME.md).

`EpochReplace.tla` is a deliberately finite protocol model for one live
eBPFOS object. It checks stable object/capability identity, non-amplifying
provider authority, ordered replacement, a state-mutating E3 fault, an
acquisition/fence race, and reconstruction of E4 from retained evidence.

This is a protocol model, not a model of Linux, eBPF instructions, BPF maps,
the verifier, SRCU, kernel memory ordering, or KVM.

## Concrete providers and the refinement map

There is no writable abstract `value` variable. `GhostValue` is defined only
as `Len(opLog)`, where `opLog` is the history of successful calls. The old,
E2, E3, and E4 providers instead own concrete `oldState`, `e2State`,
`e3State`, and `e4State` variables.

Every successful provider action computes `callResult` from its concrete
provider state and then appends the call ID to `opLog`. In particular,
`CommitE3(c)` returns `e3State + 1`, and the E4 branch of `CommitActive(c)`
returns `e4State + 1`. `ProviderConcreteRefinement` checks that the active
provider's concrete state agrees with the history-derived ghost state and
that each E3 delta result follows from the frozen E2 base plus its concrete
E3 commit position.

The abstract refinement map contains stable identity, capability rights,
`opLog`, call statuses, and results. It hides all provider state, epochs,
routes, migration state, poison state, fences, reconstruction, and retries.
`AbstractHistorySpec` therefore permits only invocation and one successful
history append; every control step and the private poison mutation must
project to an abstract stutter.

## Modeled protocol

The old-to-E2 path retains the snapshot/delta/freeze protocol:

1. `BeginReplace` copies concrete `oldState` and the history frontier.
2. Old commits continue while `migrationDelta` records their order.
3. `ReplayOne` applies each delta to private concrete `e2State`.
4. `FreezeFrontier` stops successful old commits.
5. `CommitReplacement` publishes E2 only after exact catch-up. It appends a
   fresh epoch and a matching route-audit record.

The E3-to-E4 path makes the fault race and recovery evidence explicit:

1. `ArmE3` publishes E3 at a fresh epoch and stores the current history index
   in the E3 route record. `e2BaseState` and `e2BaseLog` must remain equal to
   that immutable capture.
2. `AcquireE3BeforeMutation` records normal route acquisitions.
3. `MutateE3` changes E3's concrete private poison bit and marks its call
   faulted, but deliberately does not fence the route.
4. `AcquireE3BetweenMutationAndFence` permits the real acquisition race in
   that open window. `FenceE3` then records the exact acquisition frontier.
   The canonical model permits no new E3 acquisition afterward.
5. Already acquired non-faulting calls may finish. Only `CommitE3` can append
   `e3DeltaLog`, and it appends only a successful call while deriving the
   result from concrete `e3State`.
6. `DrainDiscardBeginE4` requires every acquired E3 call to have finished,
   records the successful-call frontier, freezes the delta, discards E3, and
   initializes concrete `e4State` from the original E2 base.
7. `ReplayE3Delta` consumes the frozen delta in order. E4 publication requires
   exact replay and appends a fresh route/epoch record before the faulting
   invocation is retried once.

`routeHistory` records provider, epoch, captured base, and publication
frontier. `RouteEpochBinding` constrains the complete provider sequence
`old -> e2 -> e3 -> e4`, binds the active route to the last audit record, and
binds every record to `epochHistory`. `EpochsAreFresh` requires consecutive,
never-reused epochs. Together these prevent an unrecorded or same-epoch route
change.

`E2BaseImmutable` does not merely compare the base with a mutable shadow. It
reconstructs the required base from the immutable base index in the E3 route
record and the corresponding prefix of `opLog`. `E3DeltaExact` similarly
requires the delta to be exactly the successful E3 suffix through the drained
frontier, with every entry committed in the E3 epoch. After drain,
`deltaFrozen` remains true and the suffix cannot be relabeled or cleared.
`RecoveryConsumesFrozenInputs` requires each E4 reconstruction state to equal
the original route-captured base plus an exact prefix of that frozen delta.

## Positive TLC gate

Install the pinned official TLA+ 1.7.4 jar and verify its SHA-256:

```sh
make formal-setup
```

Run the structural check and the canonical TLC configuration:

```sh
make formal-check
```

`formal-setup` accepts the jar only at SHA-256
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.
The canonical configuration fixes `Mutation = "none"`, uses three calls, five
possible epochs, and a counter bound of three. TLC 2.19 checked the temporal
refinement property and all nineteen invariants on 2026-08-15:

```text
Model checking completed. No error has been found.
4219 states generated, 2620 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 20.
```

Run line/action coverage separately:

```sh
make formal-coverage
```

The coverage run completed the same state graph. All canonical fault-path
actions had nonzero successor counts. Crucially, the named race-window action
was exercised rather than only parsed:

```text
<AcquireE3BeforeMutation ...>: 120:174
<AcquireE3BetweenMutationAndFence ...>: 0:54
<CommitE3 ...>: 294:558
<MutateE3 ...>: 294:294
<FenceE3 ...>: 294:294
<DrainDiscardBeginE4 ...>: 180:180
<ReplayE3Delta ...>: 132:132
<PublishE4AndRetry ...>: 180:180
```

The first number is newly discovered distinct successors and the second is
all successors. The race-window action's 54 successors were duplicates of
states reachable by other interleavings, hence `0:54`; they still show that
TLC executed the transition. Coverage is a non-vacuity check, not liveness.

## Executable negative-model gate

The `EpochReplace` portion of `make formal-mutants` runs three intentionally
broken configurations and requires TLC to reject each for its named semantic
property. A parse error, type error, wrong invariant, or unexpectedly
successful run fails the gate. The streaming portion is documented below.

```text
MUTANT_CAUGHT name=MutantFenceAfterAcquire invariant=AdmissionFence 1898 states generated, 972 distinct states found, 247 states left on queue.
MUTANT_CAUGHT name=MutantPublishNoEpoch invariant=RouteEpochBinding 1969 states generated, 1004 distinct states found, 247 states left on queue.
MUTANT_CAUGHT name=MutantRewriteBaseClearDelta invariant=E2BaseImmutable 2898 states generated, 1604 distinct states found, 323 states left on queue.
FORMAL_MUTANTS_PASS all deliberately broken protocols were rejected
```

The injected defects are:

- `fence_after_acquire`: admits a new E3 acquisition after `FenceE3` fixed its
  frontier; `AdmissionFence` detects the additional acquisition.
- `publish_no_epoch`: changes the active route to E4 without adding a fresh
  epoch/route record; `RouteEpochBinding` detects the unrecorded route.
- `rewrite_base_clear_delta`: rewrites the retained base to current E3 state
  and clears a nonempty successful delta at drain; `E2BaseImmutable` detects
  disagreement with the original E3 route capture.

`formal/static-check.sh` remains a structural fallback. It checks configured
names, required actions, the absence of a writable ghost value, and mutant
artifacts. It is not a parser or model checker.

## Explicit safety-only boundary

`Spec` contains no `WF_` or `SF_` fairness condition. These runs establish
bounded safety only. They do not prove that a pending call drains, E3 is
fenced, replay completes, E4 is published, or any retry returns.

The model also does not prove:

- implementation correspondence between C/SRCU/eBPF/KVM behavior and these
  TLA+ actions;
- unbounded safety beyond three calls, one object, and five epochs;
- open-system composition, cross-object invariants, interrupts, DMA,
  callbacks, or external side effects;
- crash durability or power-loss acknowledgment ordering;
- full POSIX file semantics, offsets, mappings, metadata, or tmpfs/VFS
  behavior.

The next formal obligation is an implementation-refinement connection and an
unbounded open-composition proof. Passing this finite safety model must not be
reported as either result.

## Streaming catch-up model

`StreamingCatchup.tla` is a separate, one-shot refinement of the old-to-E2
replacement path. Keeping it separate avoids multiplying the E3/E4 fault
state space and, more importantly, makes the streaming evidence explicit
rather than deriving it from the counter ghost in `EpochReplace.tla`.

The bounded configuration has three unique writer IDs, a two-entry fixed
ring, and one-entry controller batches. A writer ID also denotes one distinct
byte chunk. The state machine keeps these independently writable histories
and frontiers:

- `sourceEffects` is the concrete order of source-side writer effects;
- `enqueueAcks` records effects that atomically obtained a ring slot;
- `captured = dequeued \o ring` separates payload transferred out of the
  physical ring from payload still occupying ring slots;
- `dequeued = released \o batch` and therefore
  `captured = released \o batch \o ring` express payload custody: every
  unverified dequeued chunk remains in the persistent inflight batch;
- `replayed` and `candidateBytes` are the candidate's cumulative replay and
  concrete exported byte image;
- `verified` and `verifiedBytes` are cumulative per-batch evidence: they
  advance when the current batch interval exports the expected bytes, but do
  not assert that previously released intervals remain unchanged;
- `fullValidation` is a distinct freeze-time witness over the complete
  source and candidate images, including all previously released batches;
- `head`, `tail`, `replayFrontier`, `verifyFrontier`, and `freezeTail` are
  explicit protocol frontiers, not aliases for a writable abstract value.

`TakeBatch` atomically copies a bounded FIFO prefix into `batch`, advances the
physical `head`, removes those entries from `ring`, and wakes backpressured
writers. The freed physical slots may be reused immediately while the old
payload remains owned by the persistent batch. `ReplayBatch` applies that
owned payload in FIFO order. `VerifyBatch` compares the concrete candidate
bytes only over the current batch interval. Only `ReleaseBatch` may discard
the batch, and only after that incremental check. Thus slot reuse and payload
reclamation are intentionally different events, and incremental validation
is intentionally not a full-image claim. Freeze keeps source effects from
advancing past `freezeTail`; while frozen the ordered frontiers satisfy
`verifyFrontier <= replayFrontier <= head <= freezeTail = tail`.
After those frontiers agree, the separate `ValidateFullImage` action compares
the entire candidate image with `SourceBytes` and records the validated tail.
Publication requires `head = freezeTail = tail`,
`captured = replayed = verified = released`, and that exact full-image witness
for the same frozen tail before it changes the route and epoch.

Both publication and abort advance a selection generation and convert old
selected or waiting writers to `woken`. `TerminalWaitersCanReselect` checks
that no terminal state strands a waiter, that each terminal wake has a stale
pre-transition generation, and that `ReselectWoken(w)` is enabled. This is an
enabledness safety check only; it does not claim that the scheduler will
eventually take the reselect action.

Run the canonical check with the same pinned TLA+ jar used by the epoch
model:

```sh
./formal/check-streaming.sh .build/tools/tla2tools.jar check
```

TLC 2.19 exhaustively checked the declared bounds on 2026-08-15:

```text
Model checking completed. No error has been found.
3453 states generated, 2025 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 22.
```

Run action coverage and a full streaming-publication reachability witness:

```sh
./formal/check-streaming.sh .build/tools/tla2tools.jar coverage
./formal/check-streaming.sh .build/tools/tla2tools.jar witness
```

Every canonical action had a nonzero successor count. Selected counts were:

```text
<BlockOnFull ...>: 6:6
<TakeBatch ...>: 72:126
<ReplayBatch ...>: 78:144
<VerifyBatch ...>: 78:144
<ReleaseBatch ...>: 78:144
<ValidateFullImage ...>: 50:100
<Publish ...>: 38:50
<Abort ...>: 488:702
<ReselectWoken ...>: 0:528
```

As in the epoch model, the first coverage number counts new distinct
successors and the second counts all successors. `ReselectWoken` therefore
was executed 528 times even though those interleavings reached states found
through other schedules. The witness gate deliberately negates one target
state and requires TLC to produce a trace with `phase = "published"`,
`freezeTail = head = 3`, the exact three-chunk candidate image, and
`fullValidation = [state |-> "validated", tail |-> 3]`. Because
`BatchSize = 1`, that trace necessarily performs three take/replay/verify/
release rounds followed by the final full-image action; it is not a
zero-delta, single-batch, or validation-free publication.

The same witness command also requires a second trace with a nonempty
`batch`, `batchPhase = "taken"`, and a physically full two-entry ring after
the third write. This demonstrates the correspondence-critical interleaving:
the producer reused the transferred slot before replay or verification, while
the batch still retained the old payload. TLC reached that target after 739
generated and 456 distinct states.

`make formal-mutants` now checks the original three epoch mutants and eight
streaming mutants. The streaming results were:

```text
MUTANT_CAUGHT name=StreamingMutantLostDelta invariant=NoLostOrDuplicateDelta 9 states generated, 9 distinct states found, 6 states left on queue.
MUTANT_CAUGHT name=StreamingMutantDuplicateReplay invariant=ReplayFIFOFrontier 121 states generated, 86 distinct states found, 53 states left on queue.
MUTANT_CAUGHT name=StreamingMutantDropBatchPayload invariant=PayloadCustody 39 states generated, 32 distinct states found, 22 states left on queue.
MUTANT_CAUGHT name=StreamingMutantUnverifiedOwnershipDrop invariant=ReleasedOnlyAfterVerify 293 states generated, 189 distinct states found, 102 states left on queue.
MUTANT_CAUGHT name=StreamingMutantFullRingCommit invariant=WriterEffectOnlyAfterEnqueue 421 states generated, 266 distinct states found, 129 states left on queue.
MUTANT_CAUGHT name=StreamingMutantStaleWaiter invariant=TerminalWaitersCanReselect 738 states generated, 456 distinct states found, 189 states left on queue.
MUTANT_CAUGHT name=StreamingMutantSkipFullValidation invariant=PublishRequiresFullValidation 23 states generated, 20 distinct states found, 14 states left on queue.
MUTANT_CAUGHT name=StreamingMutantCorruptReleasedPublish invariant=PublishedFullImageExact 3279 states generated, 1903 distinct states found, 107 states left on queue.
```

The mutations respectively drop an acknowledged delta, replay a batch twice,
lose the copied batch payload while reusing its ring slot, release batch
ownership before byte verification, apply a writer effect while the ring is
full without an enqueue acknowledgment, and leave a backpressured writer
asleep across publication or abort. The final two defects publish without a
full validation witness and corrupt an already released interval while a
later batch still passes its local interval check, then publish. The latter
is the executable counterexample to treating per-batch validation as
cumulative full-image equivalence.

The streaming model is bounded safety, not an unbounded ring proof. It has no
`WF_`/`SF_` condition and proves neither controller progress nor writer
progress. Writer IDs stand for byte chunks rather than arbitrary byte arrays,
crashes and durability are absent, and there is no correspondence proof from
the TLA+ actions to the kernel C implementation, locks, memory ordering, or
KVM observations.

## Recovery admission and preinstalled E4 model

`RecoveryAdmission.tla` isolates the correspondence-critical E3 fault path
from the broader counter model.  Its canonical configuration has four
invocations, a two-entry recovery log, and the fixed route epochs
`E2@2 -> E3@3 -> E4@4`.  The model makes these protocol obligations explicit:

1. The kernel-owned canonical E2 byte image never changes.  A private E4
   resource and bounded delta log are prepared before E3 can be published.
2. Every E3 admission binds provider, epoch, and a unique acquire ID before
   that invocation may enter the single execution mutex.
3. The faulting E3 attempt writes a private forensic marker first.  A
   separate `OpenRaceWindow` action then enables
   `AcquireBetweenMutationAndFence`; only afterward may
   `FenceAdmissions` close E3 admission.
4. Tokens bound before the fence remain valid.  Under the execution mutex,
   each nonfaulting token either appends one semantic effect and its delta in
   the same commit-order action, or releases without an effect.  If the log
   is full, `BackpressureOnFull` releases the mutex without changing the E3
   image, commit history, or delta.
5. Drain freezes the successful-E3 delta.  E4 reconstruction consumes the
   immutable E2 base and that delta in order.  Publication requires the
   prepared E4 resource, exact replay, and a fresh epoch.
6. The original faulting invocation is then rebound to E4 with a new acquire
   ID before it re-enters the mutex.  Only that retry may commit the
   invocation, and it may do so exactly once.

The abstract refinement property exposes only `commitLog`.  Preparation,
admission, the private fault, fencing, reconstruction, epoch changes, and
retry binding must project to stuttering steps; an E3 success or the final E4
retry projects to one unique abstract commit.

Run all positive, coverage, witness, and negative gates directly with:

```sh
./formal/check-recovery.sh .build/tools/tla2tools.jar all
```

TLC 2.19 exhaustively checked the canonical bounds on 2026-08-15:

```text
Model checking completed. No error has been found.
50628 states generated, 26052 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 27.
```

Every canonical action had nonzero successor coverage.  Selected counts were:

```text
<AcquireBeforeMarker ...>: 64:1234
<AcquireBetweenMutationAndFence ...>: 399:651
<EnterE3Mutex ...>: 2581:7192
<CommitE3 ...>: 1554:4893
<BackpressureOnFull ...>: 540:1044
<FaultPrivateMutation ...>: 277:1255
<OpenRaceWindow ...>: 2089:2089
<FenceAdmissions ...>: 5053:5053
<DrainTokens ...>: 1159:1159
<ReplayOneDelta ...>: 1845:1845
<PublishE4 ...>: 1159:1159
<AcquireRetry ...>: 1159:1159
<CommitRetry ...>: 1159:1159
```

Coverage alone is not treated as a progress proof.  Two false-invariant
reachability gates additionally require concrete traces.  TLC reached a
post-fence state containing an actual between-mutation-and-fence acquisition
after 1,717 generated / 922 distinct states.  It also reached a complete
recovery with a full two-entry delta, a race-window acquisition, a
race-window token that is backpressured, exact E4 bytes, a fresh epoch, and
exactly one same-ID
retry commit after 50,275 generated / 25,699 distinct states.

Ten executable mutants are each required to fail their named semantic
invariant, rather than fail parsing or type checking:

```text
RecoveryMutantFenceBeforeRace          -> ForensicRaceOrdering
RecoveryMutantPostFenceAcquire         -> AdmissionFence
RecoveryMutantMutableBase              -> CanonicalBaseImmutable
RecoveryMutantLostDelta                -> DeltaCommitExact
RecoveryMutantReorderedDelta           -> DeltaCommitExact
RecoveryMutantPublishUnpreparedE4      -> PublicationRequiresPreparedE4
RecoveryMutantStaleEpoch               -> FreshEpochPublication
RecoveryMutantFaultAttemptCommitted    -> FaultAttemptNeverCommits
RecoveryMutantDoubleRetry              -> RetryExactlyOnce
RecoveryMutantCapacityOverflow         -> BoundedLogBackpressure
```

This result is bounded safety only.  There are no `WF_` or `SF_` assumptions,
so it proves no liveness: it does not establish that fencing, drain,
reconstruction, publication, or retry eventually happens.  It is not a
refinement proof from the kernel C implementation, SRCU/mutex operations,
eBPF execution, compiler output, or KVM traces to these TLA+ actions.  It also
models no kernel crash, provider-process crash, power loss, persistence, or
post-crash recovery.  Passing this model must not be reported as any of those
stronger results.

## Atomic reader/writer provider split

`ProviderSplit.tla` is the formal gate for changing graph topology rather than
only replacing one implementation behind one route.  It starts with one live
provider carrying `read + append` authority and publishes a role-separated
reader/writer pair under one graph epoch.  After the combined predecessor is
retired, it can cold-seal both roles into a dormant v1 checkpoint and use one
signed, digest-bound adapter to restore the same abstract object into fresh v2
role instances at the next graph epoch.  The stable object identity and
application-visible append history do not change across either graph rewrite.

The writer is authoritative.  Its commit is the abstract append linearization
point and atomically records one ordered delta, closes the read gate, and keeps
the write syscall pending.  The reader privately applies that delta exactly
once.  Only equal reader/writer frontiers and equal images reopen reads and
return the append.  If the reader faults after writer commit, recovery resets
only the reader to the publication image and replays the retained suffix; the
writer is never invoked again.  The predecessor remains usable only by calls
captured before publication and can be retired only after those calls drain.

Cold seal closes role admission, drains every acquired role token, requires
equal reader/writer images at one frontier, and detaches both executable role
instances.  No provider is live and no operation can acquire the route while
it is checkpointed.  Invalid or mixed restore records leave that closed state
unchanged.  Wrong adapter digests, missing adapter signatures, wrong target
schemas, and authority-amplifying targets are independently rejected before
either fresh map is mutated.  Private adapter execution is separate from
publication.  A reader- or writer-partial conversion destroys and burns that
target pair while leaving the source, checkpoint, graph, and epoch unchanged.
A successful private conversion leaves both grants staged, checks
`AlphaV1(source) = AlphaV2(MuV1ToV2(source))`, and still leaves the checkpoint,
graph, and epoch unchanged.  Only a later valid `RestoreTransition` consumes
the staged grants and checkpoint, preserves the retired-predecessor witness,
and atomically publishes both fresh roles at graph epoch three.  Subsequent
append and reader-repair actions use the ordinary split protocol.

The hot-rotation branch starts instead from a live split-v1 graph and an
already verified, staged split-v2 pair.  Calls may advance the source after
that private conversion.  Publication therefore closes admission, drains
every acquired role call, refreshes both target images from the resulting
source frontier, and immediately rechecks the source graph and epoch, sealed
adapter, target identities, exact per-role authority, and both Alpha images.
The reversible pre-publication failure cell burns both grants and reopens the
unchanged graph; candidate identities remain live until the user closes their
file descriptors.  The sole success linearization point is
`CommitHotPublication`: one transition consumes both grants, changes both role
instances and their common graph epoch, records the publication frontier, and
reopens admission.  There is no fallible reply-copy action after that point.

The abstract refinement map exposes only the append history and read results.
Candidate copying, predecessor delta replay, pair publication, graph epochs,
reader catch-up, recovery, retirement, cold seal, rejected restore, and valid
restore must project to stuttering steps.
`AbstractTraceSpec` permits a unique append or a read of exactly the current
history, while the concrete invariants additionally enforce:

- atomic pair publication and one epoch for both routes;
- one signed pair naming the same predecessor object;
- authority conservation plus exact read-only/append-only roles;
- exact candidate catch-up, writer delta retention, and reader replay;
- a closed read gate and pending syscall whenever the reader lags; and
- no writer replay during reader recovery or predecessor use after retirement;
- drained, provider-free, fail-closed checkpoint dormancy;
- exact abstract-state preservation into fresh role instances;
- one-shot, validated restore without predecessor resurrection; and
- a signed, digest-changing schema adapter that cannot amplify authority and
  whose invalid inputs leave both target maps pristine;
- exact cleanup after either partial role conversion, including burned target
  pairs with no graph mutation; and
- exact Alpha equivalence while converted grants remain staged before any
  publication or epoch advance;
- a closed, drained hot-publication transaction with an exact final source,
  adapter, target-identity, role-authority, and Alpha recheck;
- reversible pre-publication rollback with unchanged graph and epoch, burned
  grants, and candidate-ID retirement only after explicit user close; and
- one indivisible hot commit for both role bindings, their epoch, frontier,
  grant consumption, and gate reopen, followed by new-role-only dispatch.

Run the canonical, coverage, reachability, and premise-removal gates directly:

```sh
./formal/check-provider-split.sh .build/tools/tla2tools.jar all
```

TLC 2.19 exhaustively checked the canonical two-write, one-call, three-epoch
bounds on 2026-08-21.  It checked the abstract trace property and all 37
invariants without an error:

```text
Model checking completed. No error has been found.
528204 states generated, 227232 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 26.
```

Action coverage exercised every canonical transition.  Selected successor
counts were:

```text
<CombinedAppend ...>: 48:76
<ReplaySplitDelta ...>: 40:90
<AcquireOld ...>: 29:68
<CompleteOld ...>: 29:364
<PublishPair ...>: 81:114
<WriterCommit ...>: 2260:4632
<ReaderApply ...>: 1876:4632
<FaultReader ...>: 3036:4632
<RecoverReaderOne ...>: 1072:2208
<RetireOld ...>: 252:504
<SealCheckpoint ...>: 196:196
<RejectInvalidRestore ...>: 196:24704
<RejectTransitionInput ...>: 5880:49408
<RollbackPartialConversion ...>: 18432:24576
<ExecutePrivateConversion ...>: 24704:24704
<RestoreTransition ...>: 14976:24704
<StageHotConversion ...>: 1176:1632
<BeginHotPublication ...>: 2568:2568
<RefreshHotPublication ...>: 1392:2784
<RollbackHotPublication ...>: 696:1392
<RetireHotFailedIds ...>: 1452:1452
<CommitHotPublication ...>: 960:1392
<CloseHotRetiredRoleFds ...>: 4320:4320
```

Seven false-invariant reachability gates reject vacuous safety.  TLC found the
original successful split/retirement and reader-only recovery traces after
495/345 and 359/256 generated/distinct states.  The private-conversion witness
burned one pair after a partial reader conversion and another after a partial
writer conversion, then reached exact Alpha equivalence on a staged third pair
without changing graph epoch after 2,616/1,628 states.  The hot-publication
witness first rolled back a fully refreshed pair, retired its failed candidate
identities, then staged again, admitted a source delta before draining, and
reached one atomic pair commit with consumed grants, old-role retirement, and
new-role dispatch after 472,291/208,986 states.  It found a cold seal, complete
role destruction, fresh pair restore, and post-restore append/catch-up after
5,767/3,422 states.  It independently reached rejection of an invalid record
with the route closed, no provider live, and state unchanged after 401/284
states.  The final witness accumulated rejection of a
bad adapter digest, an unsigned adapter, a wrong target schema, and an
authority-amplifying target with neither target map mutated after 4,321/2,619
states.

Twenty-nine executable mutants each remove one declared premise and must fail its
named semantic invariant rather than parsing, typing, or an unrelated check:

```text
ProviderSplitMutantPartialPublish      -> AtomicPairPublication
ProviderSplitMutantOpenReadLag         -> OpenReadCoherence
ProviderSplitMutantLostDelta           -> DeltaExact
ProviderSplitMutantDuplicateReplay     -> ReaderReplayExactlyOnce
ProviderSplitMutantReaderAppend        -> RoleSeparation
ProviderSplitMutantWriterRead          -> RoleSeparation
ProviderSplitMutantMixedEpoch          -> SingleEpochRouting
ProviderSplitMutantWrongPredecessor    -> SignedPairPredecessor
ProviderSplitMutantWriterReplay        -> NoWriterReplayDuringReaderRecovery
ProviderSplitMutantRetireBeforeDrain   -> RetirementAfterDrain
ProviderSplitMutantCheckpointBeforeDrain -> CheckpointClosesCalls
ProviderSplitMutantSealUnequal         -> CorruptOrMixedRestoreIsAtomic
ProviderSplitMutantReopenCheckpoint    -> CheckpointClosesCalls
ProviderSplitMutantCheckpointRoleLive  -> NoProviderLiveWhileCheckpointed
ProviderSplitMutantRestoreOneRole      -> RestoreUsesFreshRoleInstances
ProviderSplitMutantReuseCheckpoint     -> CheckpointOneShot
ProviderSplitMutantResurrectE4         -> NoE4Resurrection
ProviderSplitMutantPublishUnvalidatedRestore -> CorruptOrMixedRestoreIsAtomic
ProviderSplitMutantAcceptCorruptRestore -> CorruptOrMixedRestoreIsAtomic
ProviderSplitMutantReuseRoleInstances  -> RestoreUsesFreshRoleInstances
ProviderSplitMutantWrongAdapterDigest  -> AdapterBindingExact
ProviderSplitMutantUnsignedAdapter     -> AdapterBindingExact
ProviderSplitMutantWrongTargetSchema   -> RestoreAdapterRefines
ProviderSplitMutantRestoreAuthorityAmplification -> RestoreAuthorityConserved
ProviderSplitMutantHotPartialPublish   -> HotAtomicPairPublication
ProviderSplitMutantHotPublishWithoutRecheck -> HotPublicationRechecksExact
ProviderSplitMutantHotReopenBeforeCommit -> HotGateClosedBeforeCommit
ProviderSplitMutantHotRetireBeforeDrain -> HotRetirementAfterDrain
ProviderSplitMutantHotAuthorityAmplification -> RoleSeparation
```

This result is bounded safety, not a liveness proof.  It has no fairness
condition and does not establish that copy, drain, catch-up, recovery, or
retirement eventually completes.  The runtime `SEAL` and `RESTORE`
correspondence is covered by clean KVM runs
`split-checkpoint-seal-committed-20260821a` and
`split-checkpoint-restore-committed-20260821a`.  The admission fence drains
acquired role calls; a full writer export and reader validation produce the
canonical image; SHA-256 binds the record; and image-then-manifest copyout
precedes atomic role detachment.  Checkpointed calls return `ESHUTDOWN` and all
old role IDs disappear without E4 resurrection.

Restore verifies the complete record before map import, atomically claims a
fresh signed pair against the retained lineage and exact role identities,
imports and fully validates both maps, copies the reply before publication,
then consumes both grants and reopens the complete graph at the next epoch.
The guest rejected five invalid/mixed inputs without changing dormant state,
consumed the valid checkpoint once, read the complete restored image, appended,
and recovered an injected writer-ahead fault without either E4 or native-body
calls.  The decisive marker and exact revisions are recorded in
`docs/tmp/provider-split-20260818/split-checkpoint-restore-result.md`.

These runtime results do not prove the kernel's C memory ordering, SHA-256
implementation, BPF verifier, or signatures correct.  The model describes a
component-graph stop/start within one live boot, not host-reboot durability or
external monotonic rollback protection.  KVM now covers post-claim cleanup and
checkpoint reuse in `split-restore-rollback-committed-20260821a`, but the
runtime restore still requires the original role content digests.  The clean
`split-private-convert-engagement-final-20260821a` run separately supports the
bounded RQ1 mechanism correspondence for signed v1-to-v2 private conversion,
Alpha equivalence, failure engagement, and cleanup.  Hot publication remains
a formal obligation here until a separate clean KVM run demonstrates the
transaction under concurrent application I/O; this model alone establishes no
runtime publication, continuity, role extinction, or RQ3 result.
