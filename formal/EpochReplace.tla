----------------------------- MODULE EpochReplace -----------------------------
EXTENDS Naturals, Sequences, FiniteSets

(***************************************************************************
 * A finite safety model for one live eBPFOS object.                       *
 *                                                                         *
 * There is deliberately no writable abstract "value" variable.           *
 * GhostValue is derived solely from the successful-call history opLog.    *
 * Old, E2, E3, and E4 each have concrete provider state; successful       *
 * results are computed from that state before the history is extended.    *
 *                                                                         *
 * E3 has a logical counter plus a private poison bit.  A faulty call       *
 * mutates the poison bit, then (in a separate action) the nucleus fences   *
 * route acquisition.  Another caller may acquire E3 in that window.       *
 * Already acquired calls may finish, after which the exact successful-E3  *
 * delta is frozen.  E4 is reconstructed only from the E2 base captured in *
 * the E3 route-audit record plus that frozen delta.                        *
*)

CONSTANTS
    ObjectId,
    HandleId,
    Calls,
    AllRights,
    CapRights,
    OldRights,
    CandidateRights,
    MaxEpoch,
    MaxValue,
    Mutation

Mutations ==
    {"none", "fence_after_acquire", "publish_no_epoch",
     "rewrite_base_clear_delta"}

ASSUME ObjectId # HandleId
ASSUME Calls # {}
ASSUME IsFiniteSet(Calls)
ASSUME Cardinality(Calls) <= MaxValue
ASSUME MaxEpoch >= 4
ASSUME MaxValue >= 1
ASSUME CapRights \subseteq AllRights
ASSUME OldRights \subseteq CapRights
ASSUME CandidateRights \subseteq CapRights
ASSUME Mutation \in Mutations

CallStates     == {"idle", "pending", "committed"}
Providers      == {"old", "e2", "e3", "e4"}
ExpectedRoutes == <<"old", "e2", "e3", "e4">>
Phases         == {"none", "copying", "frozen"}
FaultPhases    ==
    {"not_armed", "active", "mutated", "fenced", "rebuilding", "recovered"}
E3CallStates   == {"none", "acquired", "faulted", "retrying", "done"}
E3MapStates    == {"absent", "clean", "poisoned", "discarded"}

RouteRecord(p, e, b, f) ==
    [provider |-> p, epoch |-> e, baseIndex |-> b, frontierIndex |-> f]

RouteRecords ==
    [provider : Providers, epoch : 1..MaxEpoch,
     baseIndex : 0..MaxValue, frontierIndex : 0..MaxValue]

Prefix(s, n) == SubSeq(s, 1, n)

VARIABLES
    objectId,            \* stable logical object identity
    handleId,            \* stable application capability identity
    capRights,           \* immutable rights on the stable capability
    providerRights,      \* rights delegated to the active provider
    epoch,
    epochHistory,
    routeHistory,        \* append-only route/epoch/base/frontier audit
    activeProvider,
    opLog,               \* sole source of the ghost abstract counter
    callStatus,
    callEpoch,
    callResult,
    phase,               \* old-to-E2 snapshot/delta migration
    oldState,
    snapshotState,
    snapshotIndex,
    migrationDelta,
    replayIndex,
    e2State,
    frontierIndex,
    faultPhase,
    e2BaseState,         \* frozen concrete E2 recovery base
    e2BaseLog,
    e3DeltaLog,          \* only successful E3 commits, in commit order
    e3FrontierIndex,
    deltaFrozen,
    e3CallState,
    e3AcquireLog,
    fenceAcquireIndex,
    e3State,             \* concrete E3 logical state
    e3Poison,            \* concrete private mutation invisible abstractly
    e3MapState,
    faultCallSet,
    e4State,             \* concrete E4 state reconstructed from base+delta
    recoveryReplayIndex,
    recoveryLog,
    retryCount

vars ==
    << objectId, handleId, capRights, providerRights, epoch, epochHistory,
       routeHistory, activeProvider, opLog, callStatus, callEpoch,
       callResult, phase, oldState, snapshotState, snapshotIndex,
       migrationDelta, replayIndex, e2State, frontierIndex, faultPhase,
       e2BaseState, e2BaseLog, e3DeltaLog, e3FrontierIndex, deltaFrozen,
       e3CallState, e3AcquireLog, fenceAcquireIndex, e3State, e3Poison,
       e3MapState, faultCallSet, e4State, recoveryReplayIndex,
       recoveryLog, retryCount >>

(***************************************************************************
 * The abstract machine sees histories, statuses, and results, but not a   *
 * mutable counter.  Provider state, epochs, routing, poison, migration,    *
 * fencing, reconstruction, and retry control are refinement-map hidden.   *
*)
abstractVars ==
    << objectId, handleId, capRights, opLog, callStatus, callResult >>

GhostValue     == Len(opLog)
LoggedCalls    == {opLog[i] : i \in 1..Len(opLog)}
E3DeltaCalls   == {e3DeltaLog[i] : i \in 1..Len(e3DeltaLog)}
AcquiredCalls  == {e3AcquireLog[i] : i \in 1..Len(e3AcquireLog)}

Init ==
    /\ objectId = ObjectId
    /\ handleId = HandleId
    /\ capRights = CapRights
    /\ providerRights = OldRights
    /\ epoch = 1
    /\ epochHistory = <<1>>
    /\ routeHistory = <<RouteRecord("old", 1, 0, 0)>>
    /\ activeProvider = "old"
    /\ opLog = <<>>
    /\ callStatus = [c \in Calls |-> "idle"]
    /\ callEpoch = [c \in Calls |-> 0]
    /\ callResult = [c \in Calls |-> 0]
    /\ phase = "none"
    /\ oldState = 0
    /\ snapshotState = 0
    /\ snapshotIndex = 0
    /\ migrationDelta = <<>>
    /\ replayIndex = 0
    /\ e2State = 0
    /\ frontierIndex = 0
    /\ faultPhase = "not_armed"
    /\ e2BaseState = 0
    /\ e2BaseLog = <<>>
    /\ e3DeltaLog = <<>>
    /\ e3FrontierIndex = 0
    /\ deltaFrozen = FALSE
    /\ e3CallState = [c \in Calls |-> "none"]
    /\ e3AcquireLog = <<>>
    /\ fenceAcquireIndex = 0
    /\ e3State = 0
    /\ e3Poison = FALSE
    /\ e3MapState = "absent"
    /\ faultCallSet = {}
    /\ e4State = 0
    /\ recoveryReplayIndex = 0
    /\ recoveryLog = <<>>
    /\ retryCount = [c \in Calls |-> 0]

Invoke(c) ==
    /\ c \in Calls
    /\ callStatus[c] = "idle"
    /\ callStatus' = [callStatus EXCEPT ![c] = "pending"]
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, opLog, callEpoch,
           callResult, phase, oldState, snapshotState, snapshotIndex,
           migrationDelta, replayIndex, e2State, frontierIndex, faultPhase,
           e2BaseState, e2BaseLog, e3DeltaLog, e3FrontierIndex,
           deltaFrozen, e3CallState, e3AcquireLog, fenceAcquireIndex,
           e3State, e3Poison, e3MapState, faultCallSet, e4State,
           recoveryReplayIndex, recoveryLog, retryCount >>

(***************************************************************************
 * A normal commit derives its result from the active provider's concrete   *
 * state.  It never writes a separate abstract value; it only appends the   *
 * successful call to opLog.                                                *
*)
CommitActive(c) ==
    /\ c \in Calls
    /\ callStatus[c] = "pending"
    /\ phase # "frozen"
    /\ activeProvider \in {"old", "e2", "e4"}
    /\ IF activeProvider = "e4" /\ c \in faultCallSet
          THEN e3CallState[c] = "retrying"
          ELSE e3CallState[c] = "none"
    /\ CASE activeProvider = "old" -> oldState < MaxValue
         [] activeProvider = "e2"  -> e2State < MaxValue
         [] OTHER                  -> e4State < MaxValue
    /\ opLog' = Append(opLog, c)
    /\ callStatus' = [callStatus EXCEPT ![c] = "committed"]
    /\ callEpoch' = [callEpoch EXCEPT ![c] = epoch]
    /\ callResult' =
        [callResult EXCEPT
           ![c] = CASE activeProvider = "old" -> oldState + 1
                    [] activeProvider = "e2"  -> e2State + 1
                    [] OTHER                  -> e4State + 1]
    /\ oldState' = IF activeProvider = "old" THEN oldState + 1 ELSE oldState
    /\ e2State' = IF activeProvider = "e2" THEN e2State + 1 ELSE e2State
    /\ e4State' = IF activeProvider = "e4" THEN e4State + 1 ELSE e4State
    /\ migrationDelta' =
        IF activeProvider = "old" /\ phase = "copying"
          THEN Append(migrationDelta, c)
          ELSE migrationDelta
    /\ e3CallState' =
        IF activeProvider = "e4" /\ c \in faultCallSet
          THEN [e3CallState EXCEPT ![c] = "done"]
          ELSE e3CallState
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, phase,
           snapshotState, snapshotIndex, replayIndex, frontierIndex,
           faultPhase, e2BaseState, e2BaseLog, e3DeltaLog,
           e3FrontierIndex, deltaFrozen, e3AcquireLog, fenceAcquireIndex,
           e3State, e3Poison, e3MapState, faultCallSet,
           recoveryReplayIndex, recoveryLog, retryCount >>

BeginReplace ==
    /\ activeProvider = "old"
    /\ phase = "none"
    /\ faultPhase = "not_armed"
    /\ CandidateRights \subseteq capRights
    /\ phase' = "copying"
    /\ snapshotState' = oldState
    /\ snapshotIndex' = Len(opLog)
    /\ migrationDelta' = <<>>
    /\ replayIndex' = 0
    /\ e2State' = oldState
    /\ frontierIndex' = Len(opLog)
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, opLog, callStatus,
           callEpoch, callResult, oldState, faultPhase, e2BaseState,
           e2BaseLog, e3DeltaLog, e3FrontierIndex, deltaFrozen,
           e3CallState, e3AcquireLog, fenceAcquireIndex, e3State,
           e3Poison, e3MapState, faultCallSet, e4State,
           recoveryReplayIndex, recoveryLog, retryCount >>

ReplayOne ==
    /\ phase \in {"copying", "frozen"}
    /\ replayIndex < Len(migrationDelta)
    /\ replayIndex' = replayIndex + 1
    /\ e2State' = e2State + 1
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, opLog, callStatus,
           callEpoch, callResult, phase, oldState, snapshotState,
           snapshotIndex, migrationDelta, frontierIndex, faultPhase,
           e2BaseState, e2BaseLog, e3DeltaLog, e3FrontierIndex,
           deltaFrozen, e3CallState, e3AcquireLog, fenceAcquireIndex,
           e3State, e3Poison, e3MapState, faultCallSet, e4State,
           recoveryReplayIndex, recoveryLog, retryCount >>

FreezeFrontier ==
    /\ phase = "copying"
    /\ phase' = "frozen"
    /\ frontierIndex' = Len(opLog)
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, opLog, callStatus,
           callEpoch, callResult, oldState, snapshotState, snapshotIndex,
           migrationDelta, replayIndex, e2State, faultPhase, e2BaseState,
           e2BaseLog, e3DeltaLog, e3FrontierIndex, deltaFrozen,
           e3CallState, e3AcquireLog, fenceAcquireIndex, e3State,
           e3Poison, e3MapState, faultCallSet, e4State,
           recoveryReplayIndex, recoveryLog, retryCount >>

CommitReplacement ==
    /\ phase = "frozen"
    /\ replayIndex = Len(migrationDelta)
    /\ e2State = oldState
    /\ frontierIndex = Len(opLog)
    /\ epoch < MaxEpoch
    /\ epoch' = epoch + 1
    /\ epochHistory' = Append(epochHistory, epoch + 1)
    /\ routeHistory' =
        Append(routeHistory, RouteRecord("e2", epoch + 1, 0, Len(opLog)))
    /\ activeProvider' = "e2"
    /\ providerRights' = CandidateRights
    /\ phase' = "none"
    /\ UNCHANGED
        << objectId, handleId, capRights, opLog, callStatus, callEpoch,
           callResult, oldState, snapshotState, snapshotIndex,
           migrationDelta, replayIndex, e2State, frontierIndex, faultPhase,
           e2BaseState, e2BaseLog, e3DeltaLog, e3FrontierIndex,
           deltaFrozen, e3CallState, e3AcquireLog, fenceAcquireIndex,
           e3State, e3Poison, e3MapState, faultCallSet, e4State,
           recoveryReplayIndex, recoveryLog, retryCount >>

AbortReplacement ==
    /\ phase \in {"copying", "frozen"}
    /\ phase' = "none"
    /\ snapshotState' = oldState
    /\ snapshotIndex' = Len(opLog)
    /\ migrationDelta' = <<>>
    /\ replayIndex' = 0
    /\ e2State' = oldState
    /\ frontierIndex' = Len(opLog)
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, opLog, callStatus,
           callEpoch, callResult, oldState, faultPhase, e2BaseState,
           e2BaseLog, e3DeltaLog, e3FrontierIndex, deltaFrozen,
           e3CallState, e3AcquireLog, fenceAcquireIndex, e3State,
           e3Poison, e3MapState, faultCallSet, e4State,
           recoveryReplayIndex, recoveryLog, retryCount >>

(***************************************************************************
 * ArmE3 records the original E2 base index in the append-only route        *
 * history.  E2 may never be rewritten after this point.                    *
*)
ArmE3 ==
    /\ activeProvider = "e2"
    /\ phase = "none"
    /\ faultPhase = "not_armed"
    /\ epoch < MaxEpoch
    /\ epoch' = epoch + 1
    /\ epochHistory' = Append(epochHistory, epoch + 1)
    /\ routeHistory' =
        Append(routeHistory,
               RouteRecord("e3", epoch + 1, Len(opLog), Len(opLog)))
    /\ activeProvider' = "e3"
    /\ providerRights' = CandidateRights
    /\ faultPhase' = "active"
    /\ e2BaseState' = e2State
    /\ e2BaseLog' = opLog
    /\ e3DeltaLog' = <<>>
    /\ e3FrontierIndex' = Len(opLog)
    /\ deltaFrozen' = FALSE
    /\ e3CallState' = [c \in Calls |-> "none"]
    /\ e3AcquireLog' = <<>>
    /\ fenceAcquireIndex' = 0
    /\ e3State' = e2State
    /\ e3Poison' = FALSE
    /\ e3MapState' = "clean"
    /\ faultCallSet' = {}
    /\ e4State' = e2State
    /\ recoveryReplayIndex' = 0
    /\ recoveryLog' = <<>>
    /\ retryCount' = [c \in Calls |-> 0]
    /\ UNCHANGED
        << objectId, handleId, capRights, opLog, callStatus, callEpoch,
           callResult, phase, oldState, snapshotState, snapshotIndex,
           migrationDelta, replayIndex, e2State, frontierIndex >>

(***************************************************************************
 * The canonical protocol admits acquisition both before the fault and in   *
 * the real race window after MutateE3 but before FenceE3.  The named        *
 * mutant additionally admits acquisition after the fence.                  *
*)
AcquireE3Common(c) ==
    /\ c \in Calls
    /\ activeProvider = "e3"
    /\ callStatus[c] = "pending"
    /\ e3CallState[c] = "none"
    /\ e3CallState' = [e3CallState EXCEPT ![c] = "acquired"]
    /\ e3AcquireLog' = Append(e3AcquireLog, c)
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, opLog, callStatus,
           callEpoch, callResult, phase, oldState, snapshotState,
           snapshotIndex, migrationDelta, replayIndex, e2State,
           frontierIndex, faultPhase, e2BaseState, e2BaseLog, e3DeltaLog,
           e3FrontierIndex, deltaFrozen, fenceAcquireIndex, e3State,
           e3Poison, e3MapState, faultCallSet, e4State,
           recoveryReplayIndex, recoveryLog, retryCount >>

AcquireE3BeforeMutation(c) ==
    /\ faultPhase = "active"
    /\ AcquireE3Common(c)

AcquireE3BetweenMutationAndFence(c) ==
    /\ faultPhase = "mutated"
    /\ AcquireE3Common(c)

AcquireE3AfterFenceMutant(c) ==
    /\ Mutation = "fence_after_acquire"
    /\ faultPhase = "fenced"
    /\ AcquireE3Common(c)

AcquireE3(c) ==
    \/ AcquireE3BeforeMutation(c)
    \/ AcquireE3BetweenMutationAndFence(c)
    \/ AcquireE3AfterFenceMutant(c)

(***************************************************************************
 * A successful E3 call derives its result from concrete e3State and is the *
 * only action that appends e3DeltaLog.  Calls acquired before the fence may *
 * finish after it.  The poison bit is a distinct concrete private effect.  *
*)
CommitE3(c) ==
    /\ c \in Calls
    /\ activeProvider = "e3"
    /\ faultPhase \in {"active", "mutated", "fenced"}
    /\ deltaFrozen = FALSE
    /\ callStatus[c] = "pending"
    /\ e3CallState[c] = "acquired"
    /\ c \notin faultCallSet
    /\ e3State < MaxValue
    /\ opLog' = Append(opLog, c)
    /\ callStatus' = [callStatus EXCEPT ![c] = "committed"]
    /\ callEpoch' = [callEpoch EXCEPT ![c] = epoch]
    /\ callResult' = [callResult EXCEPT ![c] = e3State + 1]
    /\ e3DeltaLog' = Append(e3DeltaLog, c)
    /\ e3CallState' = [e3CallState EXCEPT ![c] = "done"]
    /\ e3State' = e3State + 1
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, phase, oldState,
           snapshotState, snapshotIndex, migrationDelta, replayIndex,
           e2State, frontierIndex, faultPhase, e2BaseState, e2BaseLog,
           e3FrontierIndex, deltaFrozen, e3AcquireLog, fenceAcquireIndex,
           e3Poison, e3MapState, faultCallSet, e4State,
           recoveryReplayIndex, recoveryLog, retryCount >>

(***************************************************************************
 * Mutation and fencing are intentionally distinct actions.  MutateE3      *
 * changes concrete provider-private state and leaves the route open.       *
*)
MutateE3(c) ==
    /\ c \in Calls
    /\ activeProvider = "e3"
    /\ faultPhase = "active"
    /\ callStatus[c] = "pending"
    /\ e3CallState[c] = "acquired"
    /\ e3MapState = "clean"
    /\ ~e3Poison
    /\ faultPhase' = "mutated"
    /\ e3CallState' = [e3CallState EXCEPT ![c] = "faulted"]
    /\ e3Poison' = TRUE
    /\ e3MapState' = "poisoned"
    /\ faultCallSet' = {c}
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, opLog, callStatus,
           callEpoch, callResult, phase, oldState, snapshotState,
           snapshotIndex, migrationDelta, replayIndex, e2State,
           frontierIndex, e2BaseState, e2BaseLog, e3DeltaLog,
           e3FrontierIndex, deltaFrozen, e3AcquireLog, fenceAcquireIndex,
           e3State, e4State, recoveryReplayIndex, recoveryLog, retryCount >>

FenceE3 ==
    /\ activeProvider = "e3"
    /\ faultPhase = "mutated"
    /\ faultPhase' = "fenced"
    /\ fenceAcquireIndex' = Len(e3AcquireLog)
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, opLog, callStatus,
           callEpoch, callResult, phase, oldState, snapshotState,
           snapshotIndex, migrationDelta, replayIndex, e2State,
           frontierIndex, e2BaseState, e2BaseLog, e3DeltaLog,
           e3FrontierIndex, deltaFrozen, e3CallState, e3AcquireLog,
           e3State, e3Poison, e3MapState, faultCallSet, e4State,
           recoveryReplayIndex, recoveryLog, retryCount >>

(***************************************************************************
 * Drain fixes the successful-E3 frontier and freezes the delta.  The      *
 * rewrite_base_clear_delta mutant performs the tempting but invalid       *
 * shortcut: relabel current E3 state as the base and erase the delta.      *
*)
DrainDiscardBeginE4 ==
    /\ activeProvider = "e3"
    /\ faultPhase = "fenced"
    /\ \A c \in Calls : e3CallState[c] # "acquired"
    /\ faultPhase' = "rebuilding"
    /\ e3FrontierIndex' = Len(opLog)
    /\ deltaFrozen' = TRUE
    /\ e3MapState' = "discarded"
    /\ e2BaseState' =
        IF Mutation = "rewrite_base_clear_delta" THEN e3State ELSE e2BaseState
    /\ e2BaseLog' =
        IF Mutation = "rewrite_base_clear_delta" THEN opLog ELSE e2BaseLog
    /\ e3DeltaLog' =
        IF Mutation = "rewrite_base_clear_delta" THEN <<>> ELSE e3DeltaLog
    /\ e4State' =
        IF Mutation = "rewrite_base_clear_delta" THEN e3State ELSE e2BaseState
    /\ recoveryReplayIndex' = 0
    /\ recoveryLog' = <<>>
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, opLog, callStatus,
           callEpoch, callResult, phase, oldState, snapshotState,
           snapshotIndex, migrationDelta, replayIndex, e2State,
           frontierIndex, e3CallState, e3AcquireLog, fenceAcquireIndex,
           e3State, e3Poison, faultCallSet, retryCount >>

ReplayE3Delta ==
    /\ faultPhase = "rebuilding"
    /\ deltaFrozen
    /\ recoveryReplayIndex < Len(e3DeltaLog)
    /\ recoveryReplayIndex' = recoveryReplayIndex + 1
    /\ recoveryLog' =
        Append(recoveryLog, e3DeltaLog[recoveryReplayIndex + 1])
    /\ e4State' = e4State + 1
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, routeHistory, activeProvider, opLog, callStatus,
           callEpoch, callResult, phase, oldState, snapshotState,
           snapshotIndex, migrationDelta, replayIndex, e2State,
           frontierIndex, faultPhase, e2BaseState, e2BaseLog, e3DeltaLog,
           e3FrontierIndex, deltaFrozen, e3CallState, e3AcquireLog,
           fenceAcquireIndex, e3State, e3Poison, e3MapState, faultCallSet,
           retryCount >>

(***************************************************************************
 * The canonical E4 publication appends one fresh epoch-bound route record. *
 * publish_no_epoch changes the route but deliberately omits that witness.  *
*)
PublishE4AndRetry ==
    /\ activeProvider = "e3"
    /\ faultPhase = "rebuilding"
    /\ deltaFrozen
    /\ recoveryReplayIndex = Len(e3DeltaLog)
    /\ recoveryLog = e3DeltaLog
    /\ e3FrontierIndex = Len(opLog)
    /\ e4State = e3FrontierIndex
    /\ Cardinality(faultCallSet) = 1
    /\ epoch < MaxEpoch
    /\ epoch' =
        IF Mutation = "publish_no_epoch" THEN epoch ELSE epoch + 1
    /\ epochHistory' =
        IF Mutation = "publish_no_epoch"
          THEN epochHistory
          ELSE Append(epochHistory, epoch + 1)
    /\ routeHistory' =
        IF Mutation = "publish_no_epoch"
          THEN routeHistory
          ELSE Append(routeHistory,
                      RouteRecord("e4", epoch + 1,
                                  Len(e2BaseLog), e3FrontierIndex))
    /\ activeProvider' = "e4"
    /\ providerRights' = CandidateRights
    /\ faultPhase' = "recovered"
    /\ e3CallState' =
        [c \in Calls |->
            IF c \in faultCallSet THEN "retrying" ELSE e3CallState[c]]
    /\ retryCount' =
        [c \in Calls |->
            IF c \in faultCallSet THEN 1 ELSE retryCount[c]]
    /\ UNCHANGED
        << objectId, handleId, capRights, opLog, callStatus, callEpoch,
           callResult, phase, oldState, snapshotState, snapshotIndex,
           migrationDelta, replayIndex, e2State, frontierIndex,
           e2BaseState, e2BaseLog, e3DeltaLog, e3FrontierIndex,
           deltaFrozen, e3AcquireLog, fenceAcquireIndex, e3State,
           e3Poison, e3MapState, e4State, recoveryReplayIndex,
           recoveryLog, faultCallSet >>

Next ==
    \/ \E c \in Calls : Invoke(c)
    \/ \E c \in Calls : CommitActive(c)
    \/ BeginReplace
    \/ ReplayOne
    \/ FreezeFrontier
    \/ CommitReplacement
    \/ AbortReplacement
    \/ ArmE3
    \/ \E c \in Calls : AcquireE3(c)
    \/ \E c \in Calls : CommitE3(c)
    \/ \E c \in Calls : MutateE3(c)
    \/ FenceE3
    \/ DrainDiscardBeginE4
    \/ ReplayE3Delta
    \/ PublishE4AndRetry

Spec == Init /\ [][Next]_vars

(***************************************************************************
 * Abstract history specification used as a temporal refinement property.  *
*)
AbstractInit ==
    /\ objectId = ObjectId
    /\ handleId = HandleId
    /\ capRights = CapRights
    /\ opLog = <<>>
    /\ callStatus = [c \in Calls |-> "idle"]
    /\ callResult = [c \in Calls |-> 0]

AbstractInvoke(c) ==
    /\ c \in Calls
    /\ callStatus[c] = "idle"
    /\ callStatus' = [callStatus EXCEPT ![c] = "pending"]
    /\ UNCHANGED << objectId, handleId, capRights, opLog, callResult >>

AbstractCommit(c) ==
    /\ c \in Calls
    /\ callStatus[c] = "pending"
    /\ Len(opLog) < MaxValue
    /\ opLog' = Append(opLog, c)
    /\ callStatus' = [callStatus EXCEPT ![c] = "committed"]
    /\ callResult' = [callResult EXCEPT ![c] = Len(opLog) + 1]
    /\ UNCHANGED << objectId, handleId, capRights >>

AbstractNext ==
    \/ \E c \in Calls : AbstractInvoke(c)
    \/ \E c \in Calls : AbstractCommit(c)

AbstractHistorySpec ==
    AbstractInit /\ [][AbstractNext]_abstractVars

(***************************************************************************
 * State invariants checked by EpochReplace.cfg.                            *
*)
TypeOK ==
    /\ objectId = ObjectId
    /\ handleId = HandleId
    /\ capRights \in SUBSET AllRights
    /\ providerRights \in SUBSET AllRights
    /\ epoch \in 1..MaxEpoch
    /\ epochHistory \in Seq(1..MaxEpoch)
    /\ routeHistory \in Seq(RouteRecords)
    /\ activeProvider \in Providers
    /\ opLog \in Seq(Calls)
    /\ callStatus \in [Calls -> CallStates]
    /\ callEpoch \in [Calls -> 0..MaxEpoch]
    /\ callResult \in [Calls -> 0..MaxValue]
    /\ phase \in Phases
    /\ oldState \in 0..MaxValue
    /\ snapshotState \in 0..MaxValue
    /\ snapshotIndex \in 0..MaxValue
    /\ migrationDelta \in Seq(Calls)
    /\ replayIndex \in 0..MaxValue
    /\ e2State \in 0..MaxValue
    /\ frontierIndex \in 0..MaxValue
    /\ faultPhase \in FaultPhases
    /\ e2BaseState \in 0..MaxValue
    /\ e2BaseLog \in Seq(Calls)
    /\ e3DeltaLog \in Seq(Calls)
    /\ e3FrontierIndex \in 0..MaxValue
    /\ deltaFrozen \in BOOLEAN
    /\ e3CallState \in [Calls -> E3CallStates]
    /\ e3AcquireLog \in Seq(Calls)
    /\ fenceAcquireIndex \in 0..MaxValue
    /\ e3State \in 0..MaxValue
    /\ e3Poison \in BOOLEAN
    /\ e3MapState \in E3MapStates
    /\ faultCallSet \in SUBSET Calls
    /\ e4State \in 0..MaxValue
    /\ recoveryReplayIndex \in 0..MaxValue
    /\ recoveryLog \in Seq(Calls)
    /\ retryCount \in [Calls -> 0..1]

StableIdentity ==
    /\ objectId = ObjectId
    /\ handleId = HandleId

RightsNonAmplification ==
    /\ capRights = CapRights
    /\ providerRights \subseteq capRights
    /\ IF activeProvider = "old"
          THEN providerRights = OldRights
          ELSE providerRights = CandidateRights

CallAccounting ==
    /\ GhostValue \in 0..MaxValue
    /\ \A i, j \in 1..Len(opLog) : i # j => opLog[i] # opLog[j]
    /\ \A c \in Calls :
          (callStatus[c] = "committed") <=> (c \in LoggedCalls)
    /\ \A c \in Calls :
          callStatus[c] # "committed" =>
            /\ callEpoch[c] = 0
            /\ callResult[c] = 0
    /\ \A i \in 1..Len(opLog) :
          /\ callStatus[opLog[i]] = "committed"
          /\ callResult[opLog[i]] = i
          /\ callEpoch[opLog[i]] \in 1..epoch

ProviderConcreteRefinement ==
    /\ CASE activeProvider = "old" -> oldState = GhostValue
         [] activeProvider = "e2"  -> e2State = GhostValue
         [] activeProvider = "e3"  -> e3State = GhostValue
         [] OTHER                  -> e4State = GhostValue
    /\ \A i \in 1..Len(e3DeltaLog) :
          callResult[e3DeltaLog[i]] = e2BaseState + i

MigrationLogExact ==
    \/ phase = "none"
    \/ /\ snapshotIndex <= Len(opLog)
       /\ snapshotState = snapshotIndex
       /\ Len(migrationDelta) = Len(opLog) - snapshotIndex
       /\ \A i \in 1..Len(migrationDelta) :
             migrationDelta[i] = opLog[snapshotIndex + i]
       /\ phase = "frozen" => frontierIndex = Len(opLog)

ReplayIsExactPrefix ==
    \/ phase = "none"
    \/ /\ replayIndex <= Len(migrationDelta)
       /\ e2State = snapshotState + replayIndex

CutoverStateReady ==
    (phase = "frozen" /\ replayIndex = Len(migrationDelta)) =>
      /\ frontierIndex = Len(opLog)
      /\ e2State = oldState

EpochsAreFresh ==
    /\ Len(epochHistory) >= 1
    /\ epochHistory[1] = 1
    /\ epoch = epochHistory[Len(epochHistory)]
    /\ \A i \in 1..(Len(epochHistory) - 1) :
          epochHistory[i + 1] = epochHistory[i] + 1

(***************************************************************************
 * The allowed provider sequence plus the last-record binding means every   *
 * route change is represented by exactly one corresponding epoch record.   *
*)
RouteEpochBinding ==
    /\ Len(routeHistory) = Len(epochHistory)
    /\ Len(routeHistory) \in 1..Len(ExpectedRoutes)
    /\ \A i \in 1..Len(routeHistory) :
          /\ routeHistory[i].provider = ExpectedRoutes[i]
          /\ routeHistory[i].epoch = epochHistory[i]
    /\ activeProvider = routeHistory[Len(routeHistory)].provider
    /\ epoch = routeHistory[Len(routeHistory)].epoch
    /\ routeHistory[1] = RouteRecord("old", 1, 0, 0)

MigrationControl ==
    phase # "none" =>
      /\ activeProvider = "old"
      /\ faultPhase = "not_armed"

FaultLifecycle ==
    /\ Cardinality(faultCallSet) <= 1
    /\ CASE faultPhase = "not_armed" ->
              /\ activeProvider \in {"old", "e2"}
              /\ e3MapState = "absent"
              /\ ~e3Poison
              /\ faultCallSet = {}
         [] faultPhase = "active" ->
              /\ activeProvider = "e3"
              /\ e3MapState = "clean"
              /\ ~e3Poison
              /\ faultCallSet = {}
         [] faultPhase = "mutated" ->
              /\ activeProvider = "e3"
              /\ e3MapState = "poisoned"
              /\ e3Poison
              /\ Cardinality(faultCallSet) = 1
         [] faultPhase = "fenced" ->
              /\ activeProvider = "e3"
              /\ e3MapState = "poisoned"
              /\ e3Poison
              /\ Cardinality(faultCallSet) = 1
         [] faultPhase = "rebuilding" ->
              /\ activeProvider = "e3"
              /\ e3MapState = "discarded"
              /\ e3Poison
              /\ Cardinality(faultCallSet) = 1
         [] OTHER ->
              /\ faultPhase = "recovered"
              /\ activeProvider = "e4"
              /\ e3MapState = "discarded"
              /\ e3Poison
              /\ Cardinality(faultCallSet) = 1

(***************************************************************************
 * The E3 route record is the immutable capture witness.  Rewriting both    *
 * the base and its local log cannot rewrite this append-only audit record. *
*)
E2BaseImmutable ==
    \/ faultPhase = "not_armed"
    \/ /\ Len(routeHistory) >= 3
       /\ routeHistory[3].provider = "e3"
       /\ e2BaseState = routeHistory[3].baseIndex
       /\ e2BaseLog = Prefix(opLog, routeHistory[3].baseIndex)
       /\ Len(e2BaseLog) = routeHistory[3].baseIndex
       /\ Len(routeHistory) = 4 =>
             routeHistory[4].baseIndex = routeHistory[3].baseIndex

(***************************************************************************
 * Before drain the delta is exactly the live E3 suffix.  Drain records its *
 * frontier and freezes it; later E4 commits may extend opLog but not delta. *
*)
E3DeltaExact ==
    \/ faultPhase = "not_armed"
    \/ /\ faultPhase \in {"active", "mutated", "fenced"}
       /\ ~deltaFrozen
       /\ Len(e3DeltaLog) = Len(opLog) - Len(e2BaseLog)
       /\ \A i \in 1..Len(e3DeltaLog) :
             e3DeltaLog[i] = opLog[Len(e2BaseLog) + i]
    \/ /\ faultPhase \in {"rebuilding", "recovered"}
       /\ deltaFrozen
       /\ e3FrontierIndex = Len(e2BaseLog) + Len(e3DeltaLog)
       /\ e3FrontierIndex <= Len(opLog)
       /\ \A i \in 1..Len(e3DeltaLog) :
             e3DeltaLog[i] = opLog[Len(e2BaseLog) + i]
    /\ faultPhase # "not_armed" =>
          /\ Len(routeHistory) >= 3
          /\ \A i \in 1..Len(e3DeltaLog) :
                /\ callEpoch[e3DeltaLog[i]] = routeHistory[3].epoch
                /\ e3CallState[e3DeltaLog[i]] = "done"

AdmissionFence ==
    /\ \A i, j \in 1..Len(e3AcquireLog) :
          i # j => e3AcquireLog[i] # e3AcquireLog[j]
    /\ \A c \in Calls :
          e3CallState[c] \in {"acquired", "faulted", "done"} =>
            c \in AcquiredCalls
    /\ faultPhase \in {"fenced", "rebuilding", "recovered"} =>
          /\ fenceAcquireIndex = Len(e3AcquireLog)
          /\ fenceAcquireIndex <= Cardinality(Calls)

E3PrivateState ==
    /\ faultPhase = "active" =>
          /\ e3State = e2BaseState + Len(e3DeltaLog)
          /\ ~e3Poison
    /\ faultPhase \in {"mutated", "fenced", "rebuilding", "recovered"} =>
          /\ e3State = e2BaseState + Len(e3DeltaLog)
          /\ e3Poison

(***************************************************************************
 * Every E4 reconstruction state is the original route-captured E2 base    *
 * plus an exact prefix of the frozen successful-E3 delta.                  *
*)
RecoveryConsumesFrozenInputs ==
    /\ faultPhase = "rebuilding" =>
          /\ deltaFrozen
          /\ recoveryReplayIndex = Len(recoveryLog)
          /\ recoveryReplayIndex <= Len(e3DeltaLog)
          /\ e4State = e2BaseState + recoveryReplayIndex
          /\ recoveryLog = Prefix(e3DeltaLog, recoveryReplayIndex)
    /\ faultPhase = "recovered" =>
          /\ deltaFrozen
          /\ recoveryReplayIndex = Len(e3DeltaLog)
          /\ recoveryLog = e3DeltaLog
          /\ e3FrontierIndex = e2BaseState + Len(e3DeltaLog)
          /\ Len(routeHistory) = 4
          /\ routeHistory[4].frontierIndex = e3FrontierIndex

FaultInvocationAtomicity ==
    /\ \A c \in faultCallSet : c \notin E3DeltaCalls
    /\ faultPhase \in {"mutated", "fenced", "rebuilding"} =>
          \A c \in faultCallSet : c \notin LoggedCalls
    /\ faultPhase = "recovered" =>
          \A c \in faultCallSet :
            callStatus[c] = "committed" =>
              /\ callResult[c] > e3FrontierIndex
              /\ callEpoch[c] = epoch

RetryExactlyOnce ==
    /\ \A c \in Calls : retryCount[c] \in 0..1
    /\ faultPhase # "recovered" =>
          \A c \in Calls : retryCount[c] = 0
    /\ \A c \in Calls :
          c \in faultCallSet =>
            CASE faultPhase \in {"mutated", "fenced", "rebuilding"} ->
                   /\ callStatus[c] = "pending"
                   /\ e3CallState[c] = "faulted"
                   /\ retryCount[c] = 0
              [] faultPhase = "recovered" ->
                   /\ retryCount[c] = 1
                   /\ \/ /\ callStatus[c] = "pending"
                            /\ e3CallState[c] = "retrying"
                      \/ /\ callStatus[c] = "committed"
                            /\ e3CallState[c] = "done"
                            /\ callEpoch[c] = epoch
              [] OTHER -> FALSE
    /\ \A c \in Calls : c \notin faultCallSet => retryCount[c] = 0
    /\ \A c \in Calls :
          e3CallState[c] = "acquired" =>
            /\ callStatus[c] = "pending"
            /\ activeProvider = "e3"
            /\ faultPhase \in {"active", "mutated", "fenced"}
    /\ \A c \in Calls :
          e3CallState[c] = "done" => callStatus[c] = "committed"

=============================================================================
