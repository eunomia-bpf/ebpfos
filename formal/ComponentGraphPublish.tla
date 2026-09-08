----------------------- MODULE ComponentGraphPublish -----------------------
EXTENDS Naturals, FiniteSets

(***************************************************************************
 * Small, role-parametric safety model for one typed component-graph       *
 * publication.  Linux/file details are deliberately absent.  A graph is   *
 * a total function from typed roles to bindings; every binding names its   *
 * imports, exports, concrete instance, and authority.  Publication changes *
 * all roles and their common epoch in one transition.                      *
 *                                                                         *
 * This finite model does not prove the kernel C implementation, liveness,  *
 * hashing, signatures, verifier behavior, or unbounded composition.        *
 *************************************************************************)

CONSTANTS Roles, Calls, ObjectId, NoRole, ExplicitGrant, MaxEpoch, MaxOps,
          Mutation

Mutations ==
    {"none", "partial_publish", "mixed_epoch", "amplify_authority",
     "commit_without_recheck", "reopen_before_commit",
     "retire_before_drain", "partial_grant_consume", "mutate_rollback",
     "type_mismatch"}

ASSUME Roles # {}
ASSUME IsFiniteSet(Roles)
ASSUME Calls # {}
ASSUME IsFiniteSet(Calls)
ASSUME NoRole \notin Roles
ASSUME ExplicitGrant \subseteq Roles \cup {"migrate", "admin"}
ASSUME MaxEpoch >= 2
ASSUME MaxOps >= Cardinality(Calls)
ASSUME Mutation \in Mutations

Phases == {"unprepared", "staged", "draining", "committed", "rolled_back"}
Gates == {"open", "draining"}
GrantStates == {"fresh", "staged", "consumed", "burned"}
Capabilities == Roles \cup {"migrate", "admin"}

DelegatedAuthority(role) == {role, "migrate"}

Binding(instance, roleType, contractType, imports, exports, authority) ==
    [instance |-> instance,
     role_type |-> roleType,
     contract_type |-> contractType,
     imports |-> imports,
     exports |-> exports,
     authority |-> authority]

OldBindings ==
    [role \in Roles |->
       Binding(1, role, role, {role}, {role}, DelegatedAuthority(role))]

TargetAuthority(role) ==
    IF Mutation = "amplify_authority" /\ role = CHOOSE r \in Roles : TRUE
      THEN DelegatedAuthority(role) \cup {"admin"}
      ELSE DelegatedAuthority(role)

TargetBindings ==
    [role \in Roles |->
       IF Mutation = "type_mismatch" /\
          role = CHOOSE r \in Roles : TRUE
         THEN Binding(2, NoRole, NoRole, {NoRole}, {NoRole},
                      TargetAuthority(role))
         ELSE Binding(2, role, role, {role}, {role},
                      TargetAuthority(role))]

VARIABLES
    phase,
    gate,
    stableObject,
    graphEpoch,
    roleEpoch,
    graphBindings,
    activeAlpha,
    abstractState,
    operationCount,
    inflight,
    callRole,
    callEpoch,
    callInstance,
    completed,
    completedEpoch,
    postRollbackCalls,
    sourceEpoch,
    sourceBindings,
    sourceAlpha,
    sourceOperationCount,
    adapterSealed,
    targetAlpha,
    recheckedRoles,
    authorityRechecked,
    grantState,
    candidateIdsLive,
    oldIdsLive,
    rollbackSeen,
    failedIdsClosed,
    publicationCount

vars ==
    <<phase, gate, stableObject, graphEpoch, roleEpoch, graphBindings,
      activeAlpha, abstractState, operationCount, inflight, callRole,
      callEpoch, callInstance, completed, completedEpoch, postRollbackCalls, sourceEpoch,
      sourceBindings, sourceAlpha, sourceOperationCount, adapterSealed,
      targetAlpha, recheckedRoles, authorityRechecked, grantState,
      candidateIdsLive, oldIdsLive, rollbackSeen, failedIdsClosed,
      publicationCount>>

abstractVars == <<stableObject, abstractState, operationCount>>

Init ==
    /\ phase = "unprepared"
    /\ gate = "open"
    /\ stableObject = ObjectId
    /\ graphEpoch = 1
    /\ roleEpoch = [role \in Roles |-> 1]
    /\ graphBindings = OldBindings
    /\ activeAlpha = [role \in Roles |-> 0]
    /\ abstractState = 0
    /\ operationCount = 0
    /\ inflight = {}
    /\ callRole = [call \in Calls |-> NoRole]
    /\ callEpoch = [call \in Calls |-> 0]
    /\ callInstance = [call \in Calls |-> 0]
    /\ completed = {}
    /\ completedEpoch = [call \in Calls |-> 0]
    /\ postRollbackCalls = {}
    /\ sourceEpoch = 0
    /\ sourceBindings = OldBindings
    /\ sourceAlpha = 0
    /\ sourceOperationCount = 0
    /\ adapterSealed = FALSE
    /\ targetAlpha = [role \in Roles |-> 0]
    /\ recheckedRoles = {}
    /\ authorityRechecked = FALSE
    /\ grantState = [role \in Roles |-> "fresh"]
    /\ candidateIdsLive = {}
    /\ oldIdsLive = TRUE
    /\ rollbackSeen = FALSE
    /\ failedIdsClosed = FALSE
    /\ publicationCount = 0

Stage ==
    /\ phase = "unprepared"
    /\ phase' = "staged"
    /\ adapterSealed' = TRUE
    /\ targetAlpha' = [role \in Roles |-> abstractState]
    /\ grantState' = [role \in Roles |-> "staged"]
    /\ candidateIdsLive' = Roles
    /\ UNCHANGED
        <<postRollbackCalls, gate, stableObject, graphEpoch, roleEpoch, graphBindings,
          activeAlpha, abstractState, operationCount, inflight, callRole,
          callEpoch, callInstance, completed, completedEpoch, sourceEpoch,
          sourceBindings, sourceAlpha, sourceOperationCount,
          recheckedRoles, authorityRechecked, oldIdsLive, rollbackSeen,
          failedIdsClosed, publicationCount>>

Acquire(call, role) ==
    /\ call \in Calls
    /\ role \in Roles
    /\ phase \in {"staged", "committed", "rolled_back"}
    /\ gate = "open"
    /\ call \notin inflight \cup completed
    /\ inflight' = inflight \cup {call}
    /\ callRole' = [callRole EXCEPT ![call] = role]
    /\ callEpoch' = [callEpoch EXCEPT ![call] = graphEpoch]
    /\ callInstance' =
        [callInstance EXCEPT ![call] = graphBindings[role].instance]
    /\ postRollbackCalls' = IF phase = "rolled_back"
                               THEN postRollbackCalls \cup {call}
                               ELSE postRollbackCalls
    /\ UNCHANGED
        <<phase, gate, stableObject, graphEpoch, roleEpoch, graphBindings,
          activeAlpha, abstractState, operationCount, completed,
          completedEpoch, sourceEpoch, sourceBindings, sourceAlpha,
          sourceOperationCount, adapterSealed, targetAlpha, recheckedRoles,
          authorityRechecked, grantState, candidateIdsLive, oldIdsLive,
          rollbackSeen, failedIdsClosed, publicationCount>>

Complete(call) ==
    /\ call \in inflight
    /\ operationCount < MaxOps
    /\ inflight' = inflight \ {call}
    /\ completed' = completed \cup {call}
    /\ completedEpoch' = [completedEpoch EXCEPT ![call] = callEpoch[call]]
    /\ abstractState' = abstractState + 1
    /\ operationCount' = operationCount + 1
    /\ activeAlpha' = [role \in Roles |-> activeAlpha[role] + 1]
    /\ targetAlpha' =
        IF phase = "committed"
          THEN [role \in Roles |-> targetAlpha[role] + 1]
          ELSE targetAlpha
    /\ UNCHANGED
        <<postRollbackCalls, phase, gate, stableObject, graphEpoch, roleEpoch, graphBindings,
          callRole, callEpoch, callInstance, sourceEpoch, sourceBindings,
          sourceAlpha, sourceOperationCount, adapterSealed, recheckedRoles,
          authorityRechecked, grantState, candidateIdsLive, oldIdsLive,
          rollbackSeen, failedIdsClosed, publicationCount>>

BeginPublication ==
    /\ phase = "staged"
    /\ adapterSealed
    /\ grantState = [role \in Roles |-> "staged"]
    /\ candidateIdsLive = Roles
    /\ phase' = "draining"
    /\ gate' = IF Mutation = "reopen_before_commit" THEN "open"
                ELSE "draining"
    /\ sourceEpoch' = graphEpoch
    /\ sourceBindings' = graphBindings
    /\ recheckedRoles' = {}
    /\ authorityRechecked' = FALSE
    /\ UNCHANGED
        <<postRollbackCalls, stableObject, graphEpoch, roleEpoch, graphBindings, activeAlpha,
          abstractState, operationCount, inflight, callRole, callEpoch,
          callInstance, completed, completedEpoch, sourceAlpha,
          sourceOperationCount, adapterSealed, targetAlpha, grantState,
          candidateIdsLive, oldIdsLive, rollbackSeen, failedIdsClosed,
          publicationCount>>

RefreshAndRecheck ==
    /\ phase = "draining"
    /\ IF Mutation = "retire_before_drain" THEN TRUE ELSE inflight = {}
    /\ graphEpoch = sourceEpoch
    /\ graphBindings = sourceBindings
    /\ targetAlpha' = [role \in Roles |-> abstractState]
    /\ sourceAlpha' = abstractState
    /\ sourceOperationCount' = operationCount
    /\ recheckedRoles' = Roles
    /\ authorityRechecked' = TRUE
    /\ UNCHANGED
        <<postRollbackCalls, phase, gate, stableObject, graphEpoch, roleEpoch, graphBindings,
          activeAlpha, abstractState, operationCount, inflight, callRole,
          callEpoch, callInstance, completed, completedEpoch, sourceEpoch,
          sourceBindings, adapterSealed, grantState, candidateIdsLive,
          oldIdsLive, rollbackSeen, failedIdsClosed, publicationCount>>

CommitPublication ==
    /\ phase = "draining"
    /\ graphEpoch + 1 <= MaxEpoch
    /\ IF Mutation = "retire_before_drain" THEN TRUE ELSE inflight = {}
    /\ IF Mutation = "commit_without_recheck"
          THEN TRUE
          ELSE /\ recheckedRoles = Roles
               /\ authorityRechecked
               /\ adapterSealed
               /\ graphEpoch = sourceEpoch
               /\ graphBindings = sourceBindings
               /\ sourceAlpha = abstractState
               /\ sourceOperationCount = operationCount
               /\ targetAlpha = [role \in Roles |-> abstractState]
               /\ IF Mutation = "amplify_authority"
                    THEN TRUE
                    ELSE \A role \in Roles :
                           TargetBindings[role].authority \subseteq
                               DelegatedAuthority(role) \cup ExplicitGrant
    /\ phase' = "committed"
    /\ gate' = "open"
    /\ graphEpoch' = graphEpoch + 1
    /\ graphBindings' =
        IF Mutation = "partial_publish"
          THEN [graphBindings EXCEPT
                  ![CHOOSE role \in Roles : TRUE] =
                    TargetBindings[CHOOSE role \in Roles : TRUE]]
          ELSE TargetBindings
    /\ roleEpoch' =
        IF Mutation = "mixed_epoch"
          THEN [role \in Roles |->
                  IF role = CHOOSE r \in Roles : TRUE
                    THEN graphEpoch + 1 ELSE graphEpoch]
          ELSE [role \in Roles |-> graphEpoch + 1]
    /\ activeAlpha' = targetAlpha
    /\ grantState' =
        IF Mutation = "partial_grant_consume"
          THEN [role \in Roles |->
                  IF role = CHOOSE r \in Roles : TRUE
                    THEN "consumed" ELSE "staged"]
          ELSE [role \in Roles |-> "consumed"]
    /\ oldIdsLive' = (Mutation # "retire_before_drain")
    /\ publicationCount' = publicationCount + 1
    /\ UNCHANGED
        <<postRollbackCalls, stableObject, abstractState, operationCount, inflight, callRole,
          callEpoch, callInstance, completed, completedEpoch, sourceEpoch,
          sourceBindings, sourceAlpha, sourceOperationCount, adapterSealed,
          targetAlpha, recheckedRoles, authorityRechecked,
          candidateIdsLive, rollbackSeen, failedIdsClosed>>

RollbackPublication ==
    /\ phase = "draining"
    /\ phase' = "rolled_back"
    /\ gate' = "open"
    /\ graphEpoch' = IF Mutation = "mutate_rollback"
                      THEN graphEpoch + 1 ELSE graphEpoch
    /\ grantState' = [role \in Roles |-> "burned"]
    /\ rollbackSeen' = TRUE
    /\ UNCHANGED
        <<postRollbackCalls, stableObject, roleEpoch, graphBindings, activeAlpha,
          abstractState, operationCount, inflight, callRole, callEpoch,
          callInstance, completed, completedEpoch, sourceEpoch,
          sourceBindings, sourceAlpha, sourceOperationCount, adapterSealed,
          targetAlpha, recheckedRoles, authorityRechecked,
          candidateIdsLive, oldIdsLive, failedIdsClosed, publicationCount>>

CloseFailedCandidateIds ==
    /\ phase = "rolled_back"
    /\ rollbackSeen
    /\ candidateIdsLive = Roles
    /\ candidateIdsLive' = {}
    /\ failedIdsClosed' = TRUE
    /\ UNCHANGED
        <<postRollbackCalls, phase, gate, stableObject, graphEpoch, roleEpoch, graphBindings,
          activeAlpha, abstractState, operationCount, inflight, callRole,
          callEpoch, callInstance, completed, completedEpoch, sourceEpoch,
          sourceBindings, sourceAlpha, sourceOperationCount, adapterSealed,
          targetAlpha, recheckedRoles, authorityRechecked, grantState,
          oldIdsLive, rollbackSeen, publicationCount>>

CloseRetiredOldIds ==
    /\ phase = "committed"
    /\ oldIdsLive
    /\ inflight = {}
    /\ oldIdsLive' = FALSE
    /\ UNCHANGED
        <<postRollbackCalls, phase, gate, stableObject, graphEpoch, roleEpoch, graphBindings,
          activeAlpha, abstractState, operationCount, inflight, callRole,
          callEpoch, callInstance, completed, completedEpoch, sourceEpoch,
          sourceBindings, sourceAlpha, sourceOperationCount, adapterSealed,
          targetAlpha, recheckedRoles, authorityRechecked, grantState,
          candidateIdsLive, rollbackSeen, failedIdsClosed,
          publicationCount>>

Next ==
    \/ Stage
    \/ \E call \in Calls, role \in Roles : Acquire(call, role)
    \/ \E call \in Calls : Complete(call)
    \/ BeginPublication
    \/ RefreshAndRecheck
    \/ CommitPublication
    \/ RollbackPublication
    \/ CloseFailedCandidateIds
    \/ CloseRetiredOldIds

Spec == Init /\ [][Next]_vars

AbstractInit ==
    /\ stableObject = ObjectId
    /\ abstractState = 0
    /\ operationCount = 0

AbstractOperation ==
    /\ abstractState' = abstractState + 1
    /\ operationCount' = operationCount + 1
    /\ UNCHANGED stableObject

AbstractNext == AbstractOperation
AbstractTraceSpec == AbstractInit /\ [][AbstractNext]_abstractVars

TypeOK ==
    /\ phase \in Phases
    /\ gate \in Gates
    /\ graphEpoch \in 1..MaxEpoch
    /\ roleEpoch \in [Roles -> 1..MaxEpoch]
    /\ graphBindings \in
        [Roles -> [instance : {1, 2}, role_type : Roles \cup {NoRole},
                   contract_type : Roles \cup {NoRole},
                   imports : SUBSET (Roles \cup {NoRole}),
                   exports : SUBSET (Roles \cup {NoRole}),
                   authority : SUBSET Capabilities]]
    /\ activeAlpha \in [Roles -> 0..MaxOps]
    /\ abstractState \in 0..MaxOps
    /\ operationCount \in 0..MaxOps
    /\ inflight \subseteq Calls
    /\ callRole \in [Calls -> Roles \cup {NoRole}]
    /\ callEpoch \in [Calls -> 0..MaxEpoch]
    /\ callInstance \in [Calls -> 0..2]
    /\ postRollbackCalls \subseteq inflight \cup completed
    /\ completed \subseteq Calls
    /\ completedEpoch \in [Calls -> 0..MaxEpoch]
    /\ sourceEpoch \in 0..MaxEpoch
    /\ sourceBindings \in
        [Roles -> [instance : {1, 2}, role_type : Roles \cup {NoRole},
                   contract_type : Roles \cup {NoRole},
                   imports : SUBSET (Roles \cup {NoRole}),
                   exports : SUBSET (Roles \cup {NoRole}),
                   authority : SUBSET Capabilities]]
    /\ sourceAlpha \in 0..MaxOps
    /\ sourceOperationCount \in 0..MaxOps
    /\ adapterSealed \in BOOLEAN
    /\ targetAlpha \in [Roles -> 0..MaxOps]
    /\ recheckedRoles \subseteq Roles
    /\ authorityRechecked \in BOOLEAN
    /\ grantState \in [Roles -> GrantStates]
    /\ candidateIdsLive \subseteq Roles
    /\ oldIdsLive \in BOOLEAN
    /\ rollbackSeen \in BOOLEAN
    /\ failedIdsClosed \in BOOLEAN
    /\ publicationCount \in 0..1

StableObjectIdentity == stableObject = ObjectId

TypedBindings ==
    \A role \in Roles :
      /\ graphBindings[role].role_type = role
      /\ graphBindings[role].contract_type = role
      /\ graphBindings[role].imports = {role}
      /\ graphBindings[role].exports = {role}

AuthorityDoesNotAmplify ==
    \A role \in Roles :
      graphBindings[role].authority \subseteq
        DelegatedAuthority(role) \cup ExplicitGrant

AuthorityUnionDoesNotGrow ==
    UNION {graphBindings[role].authority : role \in Roles} \subseteq
      UNION {DelegatedAuthority(role) : role \in Roles} \cup ExplicitGrant

ConcreteRefinesAbstract ==
    \A role \in Roles : activeAlpha[role] = abstractState

OperationEpochsAreWhole ==
    /\ \A call \in inflight :
         /\ callEpoch[call] = graphEpoch
         /\ callInstance[call] = graphBindings[callRole[call]].instance
    /\ phase = "committed" =>
         \A call \in inflight : callInstance[call] = 2

GateClosedBeforeCommit ==
    phase = "draining" => gate = "draining"

PublicationRechecksExact ==
    phase = "committed" =>
      /\ recheckedRoles = Roles
      /\ authorityRechecked
      /\ adapterSealed
      /\ sourceEpoch + 1 = graphEpoch
      /\ sourceAlpha <= abstractState

AtomicAllRolePublication ==
    phase = "committed" =>
      /\ graphBindings = TargetBindings
      /\ roleEpoch = [role \in Roles |-> graphEpoch]
      /\ targetAlpha = activeAlpha
      /\ publicationCount = 1

GrantLifecycleCoupled ==
    \A left, right \in Roles : grantState[left] = grantState[right]

ClaimedGrantsTerminate ==
    /\ phase = "unprepared" =>
         grantState = [role \in Roles |-> "fresh"]
    /\ phase \in {"staged", "draining"} =>
         grantState = [role \in Roles |-> "staged"]
    /\ phase = "committed" =>
         grantState = [role \in Roles |-> "consumed"]
    /\ phase = "rolled_back" =>
         grantState = [role \in Roles |-> "burned"]

EpochStrictlyMonotonic == graphEpoch = 1 + publicationCount

RollbackIsExact ==
    rollbackSeen =>
      /\ phase = "rolled_back"
      /\ graphEpoch = sourceEpoch
      /\ graphBindings = sourceBindings
      /\ grantState = [role \in Roles |-> "burned"]
      /\ gate = "open"
      /\ publicationCount = 0

CandidateLifetimeIsExplicit ==
    phase = "rolled_back" /\ ~failedIdsClosed => candidateIdsLive = Roles

RetirementAfterQuiescence ==
    ~oldIdsLive =>
      /\ phase = "committed"
      /\ \A call \in inflight : callInstance[call] # 1

NoMixedRoleEpoch ==
    \A left, right \in Roles : roleEpoch[left] = roleEpoch[right]

NoCommitWitness ==
    ~(phase = "committed" /\ ~oldIdsLive /\
      \E call \in completed : completedEpoch[call] = graphEpoch)

NoRollbackWitness ==
    ~(phase = "rolled_back" /\ rollbackSeen /\ failedIdsClosed /\
      candidateIdsLive = {} /\ recheckedRoles = {} /\
      ~authorityRechecked /\ operationCount = 1 /\ completed # {})

NoRollbackContinuityWitness ==
    ~(phase = "rolled_back" /\ failedIdsClosed /\ candidateIdsLive = {} /\
      \E call \in completed \cap postRollbackCalls :
        /\ callInstance[call] = 1
        /\ completedEpoch[call] = sourceEpoch)

=============================================================================
