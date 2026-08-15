----------------------------- MODULE EpochReplace -----------------------------
EXTENDS Naturals, Sequences, FiniteSets

(***************************************************************************
 * A deliberately small model of one live eBPFOS object.                  *
 *                                                                         *
 * The application-visible abstract object is an increment-only counter.  *
 * Each call ID may commit once.  Provider execution is pure: only         *
 * CommitActive mutates authoritative state.  Replacement copies a         *
 * snapshot, records an ordered suffix of concurrent committed calls,      *
 * freezes the per-object commit mutex, catches up, and atomically          *
 * publishes a fresh epoch.  Candidate faults and route changes refine to  *
 * abstract stuttering steps.                                               *
 ***************************************************************************)

CONSTANTS
    ObjectId,
    HandleId,
    Calls,
    AllRights,
    CapRights,
    OldRights,
    CandidateRights,
    MaxEpoch,
    MaxValue

ASSUME ObjectId # HandleId
ASSUME Calls # {}
ASSUME IsFiniteSet(Calls)
ASSUME Cardinality(Calls) <= MaxValue
ASSUME MaxEpoch >= 2
ASSUME MaxValue >= 1
ASSUME CapRights \subseteq AllRights
ASSUME OldRights \subseteq CapRights
ASSUME CandidateRights \subseteq CapRights

CallStates == {"idle", "pending", "committed"}
Providers  == {"old", "candidate"}
Phases     == {"none", "copying", "frozen"}

VARIABLES
    objectId,            \* stable logical object identity
    handleId,            \* stable application capability identity
    capRights,           \* immutable rights on the stable capability
    providerRights,      \* rights delegated to the active provider
    epoch,               \* active implementation epoch; never reused
    epochHistory,        \* audit witness for epoch monotonicity
    activeProvider,
    value,               \* authoritative abstract counter state
    opLog,               \* ordered, exactly-once committed call IDs
    callStatus,
    callEpoch,
    callResult,
    phase,
    snapshotValue,
    snapshotIndex,
    deltaLog,            \* ordered opLog suffix committed after snapshot
    replayIndex,
    candidateValue,
    frontierIndex,
    faulted              \* internal provider-fault state

vars ==
    << objectId, handleId, capRights, providerRights, epoch, epochHistory,
       activeProvider, value, opLog, callStatus, callEpoch, callResult,
       phase, snapshotValue, snapshotIndex, deltaLog, replayIndex,
       candidateValue, frontierIndex, faulted >>

(***************************************************************************
 * The refinement map hides provider, epoch, migration, and fault control. *
 * A candidate fault changes only concrete control state and therefore is   *
 * an abstract stuttering step.                                              *
 ***************************************************************************)
abstractVars ==
    << objectId, handleId, capRights, value, opLog,
       callStatus, callResult >>

LoggedCalls == {opLog[i] : i \in 1..Len(opLog)}

Init ==
    /\ objectId = ObjectId
    /\ handleId = HandleId
    /\ capRights = CapRights
    /\ providerRights = OldRights
    /\ epoch = 1
    /\ epochHistory = <<1>>
    /\ activeProvider = "old"
    /\ value = 0
    /\ opLog = <<>>
    /\ callStatus = [c \in Calls |-> "idle"]
    /\ callEpoch = [c \in Calls |-> 0]
    /\ callResult = [c \in Calls |-> 0]
    /\ phase = "none"
    /\ snapshotValue = 0
    /\ snapshotIndex = 0
    /\ deltaLog = <<>>
    /\ replayIndex = 0
    /\ candidateValue = 0
    /\ frontierIndex = 0
    /\ faulted = FALSE

Invoke(c) ==
    /\ c \in Calls
    /\ callStatus[c] = "idle"
    /\ callStatus' = [callStatus EXCEPT ![c] = "pending"]
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, activeProvider, value, opLog, callEpoch,
           callResult, phase, snapshotValue, snapshotIndex, deltaLog,
           replayIndex, candidateValue, frontierIndex, faulted >>

(***************************************************************************
 * The only state-changing call step.  A pure provider attempt has already *
 * returned a delta/result; the nucleus validates epoch and serializes this *
 * commit under the per-object mutex.                                       *
 ***************************************************************************)
CommitActive(c) ==
    /\ c \in Calls
    /\ callStatus[c] = "pending"
    /\ phase # "frozen"
    /\ ~faulted
    /\ value < MaxValue
    /\ value' = value + 1
    /\ opLog' = Append(opLog, c)
    /\ callStatus' = [callStatus EXCEPT ![c] = "committed"]
    /\ callEpoch' = [callEpoch EXCEPT ![c] = epoch]
    /\ callResult' = [callResult EXCEPT ![c] = value + 1]
    /\ deltaLog' =
        IF phase = "copying" THEN Append(deltaLog, c) ELSE deltaLog
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, activeProvider, phase, snapshotValue,
           snapshotIndex, replayIndex, candidateValue, frontierIndex,
           faulted >>

BeginReplace ==
    /\ activeProvider = "old"
    /\ phase = "none"
    /\ ~faulted
    /\ epoch < MaxEpoch
    /\ CandidateRights \subseteq capRights
    /\ phase' = "copying"
    /\ snapshotValue' = value
    /\ snapshotIndex' = Len(opLog)
    /\ deltaLog' = <<>>
    /\ replayIndex' = 0
    /\ candidateValue' = value
    /\ frontierIndex' = Len(opLog)
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, activeProvider, value, opLog, callStatus,
           callEpoch, callResult, faulted >>

(***************************************************************************
 * Replay can race with old-provider commits while phase="copying".  Each  *
 * replay consumes the next ordered abstract delta, here an increment.      *
 ***************************************************************************)
ReplayOne ==
    /\ phase \in {"copying", "frozen"}
    /\ replayIndex < Len(deltaLog)
    /\ replayIndex' = replayIndex + 1
    /\ candidateValue' = candidateValue + 1
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, activeProvider, value, opLog, callStatus,
           callEpoch, callResult, phase, snapshotValue, snapshotIndex,
           deltaLog, frontierIndex, faulted >>

(***************************************************************************
 * Freeze models taking and holding the per-object commit mutex.  Invokes  *
 * may queue, but CommitActive is disabled until publication or abort.       *
 ***************************************************************************)
FreezeFrontier ==
    /\ phase = "copying"
    /\ phase' = "frozen"
    /\ frontierIndex' = Len(opLog)
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, activeProvider, value, opLog, callStatus,
           callEpoch, callResult, snapshotValue, snapshotIndex, deltaLog,
           replayIndex, candidateValue, faulted >>

(***************************************************************************
 * Atomic cutover.  Exact replay and candidateValue=value are checked       *
 * before publishing the candidate under a strictly fresh epoch.            *
 ***************************************************************************)
CommitReplacement ==
    /\ phase = "frozen"
    /\ replayIndex = Len(deltaLog)
    /\ candidateValue = value
    /\ frontierIndex = Len(opLog)
    /\ epoch < MaxEpoch
    /\ epoch' = epoch + 1
    /\ epochHistory' = Append(epochHistory, epoch + 1)
    /\ activeProvider' = "candidate"
    /\ providerRights' = CandidateRights
    /\ phase' = "none"
    /\ faulted' = FALSE
    /\ UNCHANGED
        << objectId, handleId, capRights, value, opLog, callStatus,
           callEpoch, callResult, snapshotValue, snapshotIndex, deltaLog,
           replayIndex, candidateValue, frontierIndex >>

(***************************************************************************
 * A candidate trap before publication aborts only private migration state. *
 * The abstract object, route, rights, calls, and epoch do not change.       *
 ***************************************************************************)
PrepareFault ==
    /\ phase \in {"copying", "frozen"}
    /\ phase' = "none"
    /\ snapshotValue' = value
    /\ snapshotIndex' = Len(opLog)
    /\ deltaLog' = <<>>
    /\ replayIndex' = 0
    /\ candidateValue' = value
    /\ frontierIndex' = Len(opLog)
    /\ faulted' = FALSE
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, activeProvider, value, opLog, callStatus,
           callEpoch, callResult >>

(***************************************************************************
 * A pure candidate call traps before nucleus commit.  The pending call,    *
 * authoritative state, log, rights, and epoch are unchanged: this action   *
 * is a stutter under abstractVars.                                          *
 ***************************************************************************)
CandidateCallFault(c) ==
    /\ c \in Calls
    /\ activeProvider = "candidate"
    /\ phase = "none"
    /\ ~faulted
    /\ callStatus[c] = "pending"
    /\ faulted' = TRUE
    /\ UNCHANGED
        << objectId, handleId, capRights, providerRights, epoch,
           epochHistory, activeProvider, value, opLog, callStatus,
           callEpoch, callResult, phase, snapshotValue, snapshotIndex,
           deltaLog, replayIndex, candidateValue, frontierIndex >>

(***************************************************************************
 * Forward rollback reconstructs old code from the CURRENT abstract state.  *
 * State/log/calls do not rewind, and rollback publishes another fresh       *
 * epoch rather than reusing the old epoch (no ABA).                          *
 ***************************************************************************)
RollbackFreshEpoch ==
    /\ activeProvider = "candidate"
    /\ phase = "none"
    /\ faulted
    /\ epoch < MaxEpoch
    /\ epoch' = epoch + 1
    /\ epochHistory' = Append(epochHistory, epoch + 1)
    /\ activeProvider' = "old"
    /\ providerRights' = OldRights
    /\ faulted' = FALSE
    /\ UNCHANGED
        << objectId, handleId, capRights, value, opLog, callStatus,
           callEpoch, callResult, phase, snapshotValue, snapshotIndex,
           deltaLog, replayIndex, candidateValue, frontierIndex >>

Next ==
    \/ \E c \in Calls : Invoke(c)
    \/ \E c \in Calls : CommitActive(c)
    \/ BeginReplace
    \/ ReplayOne
    \/ FreezeFrontier
    \/ CommitReplacement
    \/ PrepareFault
    \/ \E c \in Calls : CandidateCallFault(c)
    \/ RollbackFreshEpoch

Spec == Init /\ [][Next]_vars

(***************************************************************************
 * Abstract counter specification used as a TLC refinement property.        *
 * Epoch/provider/audit/migration variables are absent from abstractVars,    *
 * so all replacement and fault actions must project to stuttering.          *
 ***************************************************************************)
AbstractInit ==
    /\ objectId = ObjectId
    /\ handleId = HandleId
    /\ capRights = CapRights
    /\ value = 0
    /\ opLog = <<>>
    /\ callStatus = [c \in Calls |-> "idle"]
    /\ callResult = [c \in Calls |-> 0]

AbstractInvoke(c) ==
    /\ c \in Calls
    /\ callStatus[c] = "idle"
    /\ callStatus' = [callStatus EXCEPT ![c] = "pending"]
    /\ UNCHANGED
        << objectId, handleId, capRights, value, opLog, callResult >>

AbstractCommit(c) ==
    /\ c \in Calls
    /\ callStatus[c] = "pending"
    /\ value < MaxValue
    /\ value' = value + 1
    /\ opLog' = Append(opLog, c)
    /\ callStatus' = [callStatus EXCEPT ![c] = "committed"]
    /\ callResult' = [callResult EXCEPT ![c] = value + 1]
    /\ UNCHANGED << objectId, handleId, capRights >>

AbstractNext ==
    \/ \E c \in Calls : AbstractInvoke(c)
    \/ \E c \in Calls : AbstractCommit(c)

AbstractCounterSpec ==
    AbstractInit /\ [][AbstractNext]_abstractVars

(***************************************************************************
 * State invariants checked by EpochReplace.cfg.                            *
 ***************************************************************************)
TypeOK ==
    /\ objectId = ObjectId
    /\ handleId = HandleId
    /\ capRights \in SUBSET AllRights
    /\ providerRights \in SUBSET AllRights
    /\ epoch \in 1..MaxEpoch
    /\ epochHistory \in Seq(1..MaxEpoch)
    /\ activeProvider \in Providers
    /\ value \in 0..MaxValue
    /\ opLog \in Seq(Calls)
    /\ callStatus \in [Calls -> CallStates]
    /\ callEpoch \in [Calls -> 0..MaxEpoch]
    /\ callResult \in [Calls -> 0..MaxValue]
    /\ phase \in Phases
    /\ snapshotValue \in 0..MaxValue
    /\ snapshotIndex \in 0..MaxValue
    /\ deltaLog \in Seq(Calls)
    /\ replayIndex \in 0..MaxValue
    /\ candidateValue \in 0..MaxValue
    /\ frontierIndex \in 0..MaxValue
    /\ faulted \in BOOLEAN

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
    /\ value = Len(opLog)
    /\ \A i, j \in 1..Len(opLog) :
          i # j => opLog[i] # opLog[j]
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

MigrationLogExact ==
    \/ phase = "none"
    \/ /\ snapshotIndex <= Len(opLog)
       /\ snapshotValue = snapshotIndex
       /\ Len(deltaLog) = Len(opLog) - snapshotIndex
       /\ \A i \in 1..Len(deltaLog) :
             deltaLog[i] = opLog[snapshotIndex + i]
       /\ phase = "frozen" => frontierIndex = Len(opLog)

ReplayIsExactPrefix ==
    \/ phase = "none"
    \/ /\ replayIndex <= Len(deltaLog)
       /\ candidateValue = snapshotValue + replayIndex

CutoverStateReady ==
    (phase = "frozen" /\ replayIndex = Len(deltaLog)) =>
      /\ frontierIndex = Len(opLog)
      /\ candidateValue = value

EpochsAreFresh ==
    /\ Len(epochHistory) >= 1
    /\ epoch = epochHistory[Len(epochHistory)]
    /\ \A i \in 1..(Len(epochHistory) - 1) :
          epochHistory[i + 1] = epochHistory[i] + 1

FaultIsolation ==
    faulted =>
      /\ activeProvider = "candidate"
      /\ phase = "none"

MigrationControl ==
    phase # "none" =>
      /\ activeProvider = "old"
      /\ ~faulted

=============================================================================
