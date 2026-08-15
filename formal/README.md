# First executable replacement model

`EpochReplace.tla` is the first deliberately small formal artifact for the
eBPFOS live-object protocol. It models one stable object and capability, an
increment-only abstract state machine, concurrent calls, snapshot plus ordered
delta capture, atomic cutover to a fresh epoch, pure candidate faults, forward
rollback at another fresh epoch, and rights non-amplification.

This is a protocol model, not a model of Linux, eBPF instructions, the verifier,
or KVM.

## Modeled transition system

The only application-visible state transition is `CommitActive(c)`. A call ID
goes from `idle` to `pending` to `committed` and can enter the authoritative
`opLog` once. The active provider is treated as a pure transition function;
only the nucleus commit step changes `value`, records the call epoch, and makes
the result visible.

Replacement uses these concrete actions:

1. `BeginReplace` records snapshot state and log index `b`.
2. Old-provider commits continue and are appended, in order, to `deltaLog`.
3. `ReplayOne` applies that ordered suffix to private candidate state.
4. `FreezeFrontier` models taking and holding the per-object commit mutex at
   frontier `f`; invocations may queue, but no call can commit.
5. `CommitReplacement` requires complete replay and equal abstract state, then
   atomically publishes the candidate at epoch `e+1`.
6. `PrepareFault` discards only private migration state. `CandidateCallFault`
   marks a failed pure attempt without committing its pending call or changing
   abstract state. Both refine to abstract stuttering.
7. `RollbackFreshEpoch` reconstructs the old provider from the current
   abstract state and publishes it at another fresh epoch. It never restores a
   stale snapshot or reuses an epoch.

`capRights` is the immutable authority of the stable capability FD.
`providerRights` is always a subset and changes only between the configured old
and candidate delegations. The model intentionally has no ambient helpers,
capability exports, grants, revocations, or external device effects.

## Safety invariants

The TLC configuration asks for:

- `TypeOK`: every variable remains in its declared finite model domain.
- `StableIdentity`: object and capability identities never change.
- `RightsNonAmplification`: stable rights are immutable and active-provider
  rights never exceed them.
- `CallAccounting`: authoritative state equals the unique committed log; each
  committed call has exactly one result and one commit epoch.
- `MigrationLogExact`: during replacement, `deltaLog` is exactly the ordered
  suffix of commits after the snapshot.
- `ReplayIsExactPrefix`: candidate state is snapshot state plus exactly the
  replayed delta prefix.
- `CutoverStateReady`: a caught-up frozen candidate equals current
  authoritative state at the chosen frontier.
- `EpochsAreFresh`: every route change appends exactly the next epoch; rollback
  cannot create ABA.
- `FaultIsolation`: a recorded provider fault can exist only for the active
  candidate outside a migration transaction.
- `MigrationControl`: the old provider remains active and unfaulted throughout
  snapshot/copy/freeze; candidate publication is the single route change.

The corresponding abstract refinement map is `abstractVars`: it hides
provider identity, epoch, migration buffers, delegated provider rights, and
fault-control state. `AbstractCounterSpec` admits only `AbstractInvoke` and
`AbstractCommit`; the TLC configuration requests it as a temporal refinement
property. Preparation, cutover, candidate faults, and rollback must therefore
project to abstract stuttering steps, while invocation and successful nucleus
commit match the two abstract transitions.

## Run with TLC

Install the pinned official TLA+ 1.7.4 jar and verify its SHA-256:

```sh
make formal-setup
```

Then run the checked finite model:

```sh
make formal-check
```

`formal-setup` downloads
`https://github.com/tlaplus/tlaplus/releases/download/v1.7.4/tla2tools.jar`
and refuses the artifact unless its digest is
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.

The configuration has three calls, five possible epochs, and counter bound
three. Increase them only after this small instance passes; TLC is finite-state
evidence, not an unbounded proof.

An Apalache run can be added later, but no Apalache-specific annotations or
configuration are claimed in this artifact.

## Validation status

The official TLA+ 1.7.4 `tla2tools.jar` was downloaded from the
`tlaplus/tlaplus` release and checked locally on 2026-08-15. Its SHA-256 is
`936a262061c914694dfd669a543be24573c45d5aa0ff20a8b96b23d01e050e88`.
TLC 2.19 parsed the module, checked all ten invariants and the refinement
property, and exhaustively completed this finite configuration:

```text
Model checking completed. No error has been found.
5397 states generated, 2772 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 19.
```

This is bounded model-check evidence, not the unbounded theorem. The structural
fallback remains available as:

```sh
./formal/static-check.sh
```

It checks that the spec/config exist, all configured invariant names resolve,
and all required protocol actions and authority/epoch witnesses are present.
It does not parse TLA+ and is not a substitute for the TLC result.

Observed on the audit host:

```text
$ ./formal/static-check.sh
STATIC_CHECK_PASS files, configured invariants, and required actions present
STATIC_CHECK_LIMITATION no TLA+ parsing or state-space exploration performed
$ sh -n formal/static-check.sh
(exit 0)
$ shellcheck formal/static-check.sh
(exit 0)
```

## Explicitly not proved yet

- **Liveness:** `Spec` has no fairness conditions. It does not prove that calls,
  replay, cutover, rollback, or recovery eventually finish, nor any disruption
  bound.
- **Open-system composition:** this is one object with one contract. There is
  no assume/guarantee interface, contextual refinement proof, shared-invariant
  coordination domain, feedback, interrupt, DMA, or callback model.
- **Crash durability:** faults are fail-stop component faults while the nucleus
  and authoritative memory remain correct. Power loss, durable journals,
  acknowledgment ordering, and external-effect fencing are not modeled.
- **Implementation correspondence:** no theorem connects kernel C/RCU/eBPF
  execution or a KVM audit trace to these actions.
- **Unbounded theorem:** the general crash-safe open epoch-replacement theorem
  still requires a proof, preferably in Rocq/Iris. TLC can find bounded
  protocol counterexamples but cannot substitute for that proof.

The next honest formal gate is to add deliberate mutant modules that remove
delta capture, epoch freshness, or rights checks and preserve TLC's shortest
counterexamples, then begin the unbounded open-composition proof.
