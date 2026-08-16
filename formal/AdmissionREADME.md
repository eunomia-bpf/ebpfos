# Kernel-enforced component admission model

`Admission.tla` is a finite safety model for one managed file route, one
within-boot policy rotation, four signed one-shot grants, and two application
invocations.  It composes admission with the existing replacement boundary:
`FILE_ENROLL` enters the managed set, a fully prepared candidate moves through
`Ready -> Publish`, and every managed invocation crosses `Acquire` before it
can execute.

The model is intentionally symbolic.  `NativeContent` stands for the complete
kernel-recomputed native bootstrap identity, including the realm, host policy,
kernel ABI, native contract/interface/schema, and authority inputs.  Likewise,
the program, map, and contract digest values are distinct symbolic atoms.  TLC
checks that the exact atoms remain bound together; it does not implement or
prove SHA-256, descriptor parsing, PKCS#7, the BPF verifier, or the concrete
native digest formula.

## Concrete state and linearization points

The state variables correspond to the intended kernel protocol as follows:

| Model state | Intended implementation object |
| --- | --- |
| `policy` | Single per-boot root/realm, active generation and signed record, protected by the publication gate. |
| `route` | Managed file binding: route instance, state, epoch, content digest, policy identity, grant ID, and atomic publication audit. |
| `grants[g]` | Set-once program identity, exact map/owner facts, contract identity, captured policy, authority, FD state, and one-shot lifecycle. |
| `txn` | Ordinary or recovery transaction holding immutable grant/program/map references independently of user FD numbers. |
| `calls[c]` | Referenced route snapshot and the DRAINING wait/drop/retry state for an invocation. |
| `legacy` | A pre-activation legacy transaction/binding used to test activation straddles. |
| `executionLog` | The bounded abstract history of successfully executed invocations. |
| `flags` | Coverage-only observations; these are witnesses, not trusted implementation state. |

The important action boundaries are:

- `ActivatePolicy` and `RotatePolicy` install the signed policy while holding
  the same gate used by publication, grant claim, and managed-call acquire.
  Rotation rejects staged ordinary or recovery grants and changes the old
  binding to `draining`.
- `FileEnroll` is the sole transition into the modeled managed set.  It binds
  the recomputed native content identity to the already-live route instance.
- `BeginSeal` reserves `unlabeled -> sealing` only after policy, artifact,
  authority, and owner checks.  `SealCopyoutSuccess` makes the grant
  `sealed/fresh`; `SealCopyoutFault` restores the exact unlabeled state.
  `ConcurrentSealAttempt` observes the reservation and cannot mint a second
  capability.
- `BeginOrdinary` validates policy, owner, and exact predecessor and changes
  `fresh -> staged` in one atomic step.  `PublishOrdinary` changes the entire
  route binding and epoch while consuming the grant; `AbortOrdinary` burns it.
- `AcquireBeforeRotation` captures the referenced old binding.  A later
  `AcquireWhileDraining` drops the gate and waits.  Only `RetryWaiting` may
  acquire the current-policy E3/E4 binding; waiting itself maps to an abstract
  ready call.
- `BeginRecoveryPair` validates and claims E3 and E4 together.  Before ARM,
  abort burns both.  `ArmV2` is input-only and atomically consumes E3,
  publishes it, and changes E4 to `staged_recovery`.  The legacy ARM action is
  rejected.  `PublishE4` requires an explicit ready witness; a post-ARM
  failure burns E4 and leaves the route `fenced_failed`.
- Closing source or grant FDs, and reusing their numeric slots, cannot replace
  the immutable references already held by a claimed transaction.

The stored grant states are `absent`, `fresh`, `staged`,
`staged_recovery`, `consumed`, and `burned`.  `stale` is deliberately an
effective query state: an unused fresh grant whose captured policy no longer
equals the active policy is stale and cannot be claimed.

## Safety and refinement checks

`Admission.cfg` checks a temporal refinement property plus the following
families of invariants:

- policy trust, same-realm monotonic rotation, and exact previous-record
  linkage (`PolicyChainTrusted`);
- the unique managed-set entry and native identity (`ManagedNativeIdentity`);
- complete, atomic route publication with a fresh epoch and an admitted grant
  (`PublishedBindingsAdmitted`, `AtomicRouteBinding`);
- exact SEAL rollback, policy-at-seal equality, canonical program/map/contract
  identity, owner/exclusivity, and non-amplifying authority
  (`SealRollbackExact`, `GrantPolicyAtSeal`, `ArtifactIdentity`,
  `OwnerIdentity`, `AuthorityNonAmplification`);
- deterministic content identity kept separate from the kernel-minted grant
  ID, one-shot consumption, atomic ordinary claim, and stable transaction
  references (`ContentAndGrantSeparate`, `OneShotGrant`,
  `OrdinaryClaimAtomic`, `TxnReferenceStable`);
- exact transition predecessor, stale-grant rejection, and rotation/publish
  serialization (`ExactPredecessor`, `StagedPolicyCurrent`,
  `StaleNeverClaimed`, `PolicyPublicationLinearization`);
- DRAINING acquire behavior, no sleeping with the gate held, and no duplicate
  execution (`WaitersDropGate`, `DrainAcquireSafety`);
- fail-closed legacy mediation, input-only ARM_V2, all-or-nothing recovery pair
  ownership, exact E2 -> E3 -> E4 chain, and ready-before-E4 publication
  (`CompleteMediation`, `ArmInputOnly`, `RecoveryPairAtomic`,
  `RecoveryChainExact`, `RecoveryReadyBeforePublish`).

The refinement map exposes only managed-set enrollment, complete route
publication, invocation acquisition, and invocation execution.  Policy,
SEALING, claim, abort, rotation, FD lifetime, recovery preparation, and
failure actions must stutter.  A concrete waiting call maps to abstract
`ready`, so DRAINING wait/drop/retry is represented by one later abstract
acquire rather than a spurious execution.

## Reproducible gates

Use the same pinned TLA+ tools jar as the other formal models:

```sh
./formal/check-admission.sh .build/tools/tla2tools.jar check
./formal/check-admission.sh .build/tools/tla2tools.jar coverage
./formal/check-admission.sh .build/tools/tla2tools.jar witness
./formal/check-admission.sh .build/tools/tla2tools.jar mutants
```

`all` runs the four gates serially.  Each TLC invocation receives a private
metadata directory, so parallel or same-second runs cannot share fingerprint
or state files.

On 2026-08-15, TLC 2.19 completed the canonical graph with `Mutation =
"none"`, the refinement property, and all configured invariants:

```text
Model checking completed. No error has been found.
14372000 states generated, 2757429 distinct states found, 0 states left on queue.
The depth of the complete state graph search is 41.
```

The coverage gate requires every canonical success, rejection, wait/retry,
abort, and post-ARM failure action to have a nonzero successor count.  This
includes `RemoveLegacyBinding`, whose sole successor is a duplicate reached by
another interleaving, and the otherwise easy-to-miss paths
`ConcurrentSealAttempt`, `RejectInvalidPair`, `AttemptRotateWhileStaged`,
`AttemptOldArm`, `RetryWaiting`, `MarkRecoveryReady`, and
`FailRecoveryAfterArm`.

Five deliberately false reachability predicates require traces for:

1. native -> V1 -> V2 with the source FDs already closed;
2. pre-rotation execution plus DRAINING wait/retry and the full E3/E4 bridge;
3. exact SEAL copyout rollback plus rejection of a legacy activation straddle;
4. a fresh generation-1 grant becoming effectively stale after rotation; and
5. successful publication after source/grant FD close and numeric FD reuse.

The mutant gate checks the exact expected invariant rather than accepting an
arbitrary TLC failure:

| Removed or broken premise | Expected invariant |
| --- | --- |
| trusted root, realm, increasing generation, or previous-record link | `PolicyChainTrusted` |
| activation with a live legacy binding; legacy commit after activation | `CompleteMediation` |
| kernel native identity recomputation | `ManagedNativeIdentity` |
| admission required for publication | `PublishedBindingsAdmitted` |
| copyout rollback; SEALING reservation | `SealRollbackExact` |
| exact owner/program exclusivity | `OwnerIdentity` |
| current policy at SEAL | `GrantPolicyAtSeal` |
| program, map, or contract digest equality | `ArtifactIdentity` |
| policy authority ceiling | `AuthorityNonAmplification` |
| atomic ordinary validate-and-claim | `OrdinaryClaimAtomic` |
| exact predecessor | `ExactPredecessor` |
| stale grant rejection | `StaleNeverClaimed` |
| atomic pair claim | `RecoveryPairAtomic` |
| exact recovery bridge | `RecoveryChainExact` |
| DRAINING execute rejection | `DrainAcquireSafety` |
| drop gate before wait | `WaitersDropGate` |
| input-only ARM; old ARM cannot publish | `ArmInputOnly` |
| rotation rejected while staged | `StagedPolicyCurrent` |
| content digest and grant-ID separation | `ContentAndGrantSeparate` |
| FD-number reuse cannot rebind a transaction | `TxnReferenceStable` |
| E4 ready before publication | `RecoveryReadyBeforePublish` |
| one-shot grant consumption | `OneShotGrant` |

## Honest boundary

This is bounded safety for one file route, two policy generations, four grants,
two calls, and five publication epochs.  `Spec` has no `WF_` or `SF_`
condition.  The results do not prove eventual drain, publication, wakeup, or
recovery; unbounded or multi-object composition; descriptor parsing,
cryptography, BPF bytecode/verifier behavior, Linux lock or memory-order
correspondence; process or kernel crashes; durability; or rollback resistance
across boots.  They also do not prove the kernel C implementation or any KVM
run.  Those remain independent correspondence and real-system obligations.
