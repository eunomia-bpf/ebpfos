------------------------- MODULE RecoveryAdmission -------------------------
EXTENDS Naturals, Sequences, FiniteSets

(***************************************************************************
 * Bounded safety model for recoverable E3 -> E4 publication.              *
 *                                                                         *
 * The kernel owns one immutable canonical E2 byte image.  Before E3 can   *
 * become visible, the kernel prepares a private E4 resource and a bounded *
 * commit-order delta log.  E3 admission binds provider, epoch, and a       *
 * unique acquire ID before the invocation may enter the execution mutex.  *
 *                                                                         *
 * A fault first writes a provider-private forensic marker.  A distinct    *
 * action then exposes the real mutation-to-fence race window, in which a  *
 * caller may still acquire E3.  Fencing closes new E3 admission but does  *
 * not invalidate tokens already bound to E3.  Those tokens serialize on  *
 * the execution mutex and either commit once (with a same-action ordered  *
 * delta append) or release.  A full log backpressures before any semantic *
 * effect.  The faulting attempt never commits.                            *
 *                                                                         *
 * After all pre-fence tokens drain, E4 is reconstructed from exactly the  *
 * immutable E2 base plus the frozen successful-E3 delta.  Publication     *
 * uses a fresh epoch.  The faulting invocation is then rebound to E4,     *
 * enters the same mutex discipline, and commits exactly once on retry.    *
 *                                                                         *
 * This module contains no fairness.  It is a finite safety/refinement     *
 * model, not a proof about the C implementation, liveness, or crashes.    *
 *************************************************************************)

CONSTANTS
    Calls,
    FaultCall,
    BaseByte,
    NoCall,
    NoProvider,
    NoInvocation,
    LogCapacity,
    MaxEpoch,
    Mutation

Mutations ==
    {"none", "fence_before_race", "post_fence_acquire",
     "mutable_base", "lost_delta", "reordered_delta",
     "publish_unprepared_e4", "stale_epoch",
     "fault_attempt_committed", "double_retry", "capacity_overflow"}

ASSUME Calls # {}
ASSUME IsFiniteSet(Calls)
ASSUME FaultCall \in Calls
ASSUME Cardinality(Calls) >= LogCapacity + 2
ASSUME LogCapacity >= 2
ASSUME BaseByte \notin Calls
ASSUME NoCall \notin Calls
ASSUME NoProvider \notin Calls
ASSUME NoInvocation \notin Calls
ASSUME MaxEpoch >= 4
ASSUME Mutation \in Mutations

Providers == {"e2", "e3", "e4"}
Phases ==
    {"e2", "prepared", "active", "marker_written", "race_open",
     "fenced", "drained", "rebuilding", "ready", "published"}
CallStates ==
    {"ready", "bound", "executing", "waiting", "released",
     "committed", "faulted", "retry_pending", "retry_bound",
     "retry_executing"}
AcquireKinds == {"none", "before_marker", "between", "post_fence"}
ResourceStates == {"absent", "private", "building", "ready", "published"}
FaultOutcomes == {"none", "faulted", "committed"}

BaseImage == <<BaseByte>>
MaxE3Acquires == Cardinality(Calls)
MaxAllAcquires == Cardinality(Calls) + 1
Prefix(s, n) == SubSeq(s, 1, n)
SeqElements(s) == {s[i] : i \in 1..Len(s)}
NoDuplicates(s) ==
    \A i, j \in 1..Len(s) : i # j => s[i] # s[j]

VARIABLES
    phase,
    activeProvider,
    epoch,
    epochHistory,
    e3Epoch,
    e4Epoch,
    canonicalBase,
    recoveryPrepared,
    logPrepared,
    e4Resource,
    admissionOpen,
    raceWindowExposed,
    callState,
    boundProvider,
    boundEpoch,
    acquireId,
    acquireKind,
    acquireOrder,
    raceAcquireLog,
    nextAcquireId,
    fenceAcquireCount,
    execOwner,
    e3Image,
    commitLog,
    commitEpoch,
    deltaLog,
    frozenDelta,
    backpressureLog,
    forensicWritten,
    forensicCall,
    forensicEpoch,
    forensicAcquireId,
    faultAttemptOutcome,
    replayIndex,
    e4Image,
    e4ReadyWitness,
    retryCount,
    retryInvocation,
    retryProvider,
    retryEpoch,
    retryAcquireId

vars ==
    << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
       canonicalBase, recoveryPrepared, logPrepared, e4Resource,
       admissionOpen, raceWindowExposed, callState, boundProvider,
       boundEpoch, acquireId, acquireKind, acquireOrder, raceAcquireLog,
       nextAcquireId, fenceAcquireCount, execOwner, e3Image, commitLog,
       commitEpoch, deltaLog, frozenDelta, backpressureLog,
       forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
       faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
       retryCount, retryInvocation, retryProvider, retryEpoch,
       retryAcquireId >>

abstractVars == <<commitLog>>

Init ==
    /\ phase = "e2"
    /\ activeProvider = "e2"
    /\ epoch = 2
    /\ epochHistory = <<2>>
    /\ e3Epoch = 0
    /\ e4Epoch = 0
    /\ canonicalBase = BaseImage
    /\ recoveryPrepared = FALSE
    /\ logPrepared = FALSE
    /\ e4Resource = "absent"
    /\ admissionOpen = FALSE
    /\ raceWindowExposed = FALSE
    /\ callState = [c \in Calls |-> "ready"]
    /\ boundProvider = [c \in Calls |-> NoProvider]
    /\ boundEpoch = [c \in Calls |-> 0]
    /\ acquireId = [c \in Calls |-> 0]
    /\ acquireKind = [c \in Calls |-> "none"]
    /\ acquireOrder = <<>>
    /\ raceAcquireLog = <<>>
    /\ nextAcquireId = 1
    /\ fenceAcquireCount = 0
    /\ execOwner = NoCall
    /\ e3Image = BaseImage
    /\ commitLog = <<>>
    /\ commitEpoch = [c \in Calls |-> 0]
    /\ deltaLog = <<>>
    /\ frozenDelta = <<>>
    /\ backpressureLog = <<>>
    /\ forensicWritten = FALSE
    /\ forensicCall = NoCall
    /\ forensicEpoch = 0
    /\ forensicAcquireId = 0
    /\ faultAttemptOutcome = "none"
    /\ replayIndex = 0
    /\ e4Image = <<>>
    /\ e4ReadyWitness = FALSE
    /\ retryCount = [c \in Calls |-> 0]
    /\ retryInvocation = [c \in Calls |-> NoInvocation]
    /\ retryProvider = NoProvider
    /\ retryEpoch = 0
    /\ retryAcquireId = 0

(***************************************************************************
 * Recoverability is installed before the recoverable provider is exposed. *
 *************************************************************************)
PrepareRecovery ==
    /\ phase = "e2"
    /\ phase' = "prepared"
    /\ recoveryPrepared' = TRUE
    /\ logPrepared' = TRUE
    /\ e4Resource' = "private"
    /\ UNCHANGED
        << activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, admissionOpen, raceWindowExposed, callState,
           boundProvider, boundEpoch, acquireId, acquireKind, acquireOrder,
           raceAcquireLog, nextAcquireId, fenceAcquireCount, execOwner,
           e3Image, commitLog, commitEpoch, deltaLog, frozenDelta,
           backpressureLog, forensicWritten, forensicCall, forensicEpoch,
           forensicAcquireId, faultAttemptOutcome, replayIndex, e4Image,
           e4ReadyWitness, retryCount, retryInvocation, retryProvider,
           retryEpoch, retryAcquireId >>

PublishRecoverableE3 ==
    /\ phase = "prepared"
    /\ recoveryPrepared
    /\ logPrepared
    /\ e4Resource = "private"
    /\ epoch < MaxEpoch
    /\ phase' = "active"
    /\ activeProvider' = "e3"
    /\ epoch' = epoch + 1
    /\ epochHistory' = Append(epochHistory, epoch + 1)
    /\ e3Epoch' = epoch + 1
    /\ admissionOpen' = TRUE
    /\ e3Image' = canonicalBase
    /\ UNCHANGED
        << e4Epoch, canonicalBase, recoveryPrepared, logPrepared,
           e4Resource, raceWindowExposed, callState, boundProvider,
           boundEpoch, acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, execOwner, commitLog,
           commitEpoch, deltaLog, frozenDelta, backpressureLog,
           forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryCount, retryInvocation, retryProvider, retryEpoch,
           retryAcquireId >>

(***************************************************************************
 * E3 acquisition is a route-binding step, never an execution-mutex step.  *
 *************************************************************************)
AcquireE3Common(c, kind) ==
    /\ c \in Calls
    /\ callState[c] = "ready"
    /\ nextAcquireId <= MaxE3Acquires
    /\ callState' = [callState EXCEPT ![c] = "bound"]
    /\ boundProvider' = [boundProvider EXCEPT ![c] = activeProvider]
    /\ boundEpoch' = [boundEpoch EXCEPT ![c] = epoch]
    /\ acquireId' = [acquireId EXCEPT ![c] = nextAcquireId]
    /\ acquireKind' = [acquireKind EXCEPT ![c] = kind]
    /\ acquireOrder' = Append(acquireOrder, c)
    /\ raceAcquireLog' =
        IF kind = "between" THEN Append(raceAcquireLog, c)
        ELSE raceAcquireLog
    /\ nextAcquireId' = nextAcquireId + 1
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, fenceAcquireCount, execOwner,
           e3Image, commitLog, commitEpoch, deltaLog, frozenDelta,
           backpressureLog, forensicWritten, forensicCall, forensicEpoch,
           forensicAcquireId, faultAttemptOutcome, replayIndex, e4Image,
           e4ReadyWitness, retryCount, retryInvocation, retryProvider,
           retryEpoch, retryAcquireId >>

AcquireBeforeMarker(c) ==
    /\ phase = "active"
    /\ activeProvider = "e3"
    /\ admissionOpen
    /\ AcquireE3Common(c, "before_marker")

AcquireBetweenMutationAndFence(c) ==
    /\ phase = "race_open"
    /\ activeProvider = "e3"
    /\ admissionOpen
    /\ forensicWritten
    /\ raceWindowExposed
    /\ AcquireE3Common(c, "between")

AcquireAfterFenceMutant(c) ==
    /\ Mutation = "post_fence_acquire"
    /\ phase = "fenced"
    /\ activeProvider = "e3"
    /\ ~admissionOpen
    /\ AcquireE3Common(c, "post_fence")

(***************************************************************************
 * The execution mutex is acquired only after the immutable binding above. *
 *************************************************************************)
EnterE3Mutex(c) ==
    /\ c \in Calls
    /\ phase \in {"active", "marker_written", "race_open", "fenced"}
    /\ callState[c] = "bound"
    /\ boundProvider[c] = "e3"
    /\ boundEpoch[c] = e3Epoch
    /\ acquireId[c] > 0
    /\ execOwner = NoCall
    /\ callState' = [callState EXCEPT ![c] = "executing"]
    /\ execOwner' = c
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, e3Image, commitLog,
           commitEpoch, deltaLog, frozenDelta, backpressureLog,
           forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryCount, retryInvocation, retryProvider, retryEpoch,
           retryAcquireId >>

(***************************************************************************
 * A semantic E3 effect and its evidence append are one serialized action. *
 * The loss/reorder mutants deliberately break that correspondence.        *
 *************************************************************************)
CommitE3(c) ==
    /\ c \in Calls \ {FaultCall}
    /\ phase \in {"active", "marker_written", "race_open", "fenced"}
    /\ activeProvider = "e3"
    /\ callState[c] = "executing"
    /\ execOwner = c
    /\ Len(deltaLog) < LogCapacity
    /\ callState' = [callState EXCEPT ![c] = "committed"]
    /\ execOwner' = NoCall
    /\ e3Image' = Append(e3Image, c)
    /\ commitLog' = Append(commitLog, c)
    /\ commitEpoch' = [commitEpoch EXCEPT ![c] = boundEpoch[c]]
    /\ deltaLog' =
        IF Mutation = "lost_delta" THEN deltaLog
        ELSE IF Mutation = "reordered_delta" /\ deltaLog # <<>>
          THEN <<c>> \o deltaLog
          ELSE Append(deltaLog, c)
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, frozenDelta,
           backpressureLog, forensicWritten, forensicCall, forensicEpoch,
           forensicAcquireId, faultAttemptOutcome, replayIndex, e4Image,
           e4ReadyWitness, retryCount, retryInvocation, retryProvider,
           retryEpoch, retryAcquireId >>

CommitWhileFullMutant(c) ==
    /\ Mutation = "capacity_overflow"
    /\ c \in Calls \ {FaultCall}
    /\ phase \in {"active", "marker_written", "race_open", "fenced"}
    /\ callState[c] = "executing"
    /\ execOwner = c
    /\ Len(deltaLog) = LogCapacity
    /\ callState' = [callState EXCEPT ![c] = "committed"]
    /\ execOwner' = NoCall
    /\ e3Image' = Append(e3Image, c)
    /\ commitLog' = Append(commitLog, c)
    /\ commitEpoch' = [commitEpoch EXCEPT ![c] = boundEpoch[c]]
    /\ deltaLog' = Append(deltaLog, c)
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, frozenDelta,
           backpressureLog, forensicWritten, forensicCall, forensicEpoch,
           forensicAcquireId, faultAttemptOutcome, replayIndex, e4Image,
           e4ReadyWitness, retryCount, retryInvocation, retryProvider,
           retryEpoch, retryAcquireId >>

BackpressureOnFull(c) ==
    /\ c \in Calls \ {FaultCall}
    /\ phase \in {"active", "marker_written", "race_open", "fenced"}
    /\ callState[c] = "executing"
    /\ execOwner = c
    /\ Len(deltaLog) = LogCapacity
    /\ c \notin SeqElements(backpressureLog)
    /\ callState' = [callState EXCEPT ![c] = "waiting"]
    /\ execOwner' = NoCall
    /\ backpressureLog' = Append(backpressureLog, c)
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, e3Image, commitLog,
           commitEpoch, deltaLog, frozenDelta, forensicWritten,
           forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryCount, retryInvocation, retryProvider, retryEpoch,
           retryAcquireId >>

ReleaseToken(c) ==
    /\ c \in Calls \ {FaultCall}
    /\ phase \in {"active", "marker_written", "race_open", "fenced"}
    /\ callState[c] \in {"bound", "executing", "waiting"}
    /\ callState' = [callState EXCEPT ![c] = "released"]
    /\ execOwner' = IF execOwner = c THEN NoCall ELSE execOwner
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, e3Image, commitLog,
           commitEpoch, deltaLog, frozenDelta, backpressureLog,
           forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryCount, retryInvocation, retryProvider, retryEpoch,
           retryAcquireId >>

(***************************************************************************
 * The fault action writes only provider-private forensic state.  It leaves *
 * admission open; OpenRaceWindow is the distinct ordering point before    *
 * FenceAdmissions may close it.                                           *
 *************************************************************************)
FaultPrivateMutation ==
    /\ phase = "active"
    /\ activeProvider = "e3"
    /\ callState[FaultCall] = "executing"
    /\ execOwner = FaultCall
    /\ ~forensicWritten
    /\ phase' = "marker_written"
    /\ callState' = [callState EXCEPT ![FaultCall] = "faulted"]
    /\ execOwner' = NoCall
    /\ forensicWritten' = TRUE
    /\ forensicCall' = FaultCall
    /\ forensicEpoch' = boundEpoch[FaultCall]
    /\ forensicAcquireId' = acquireId[FaultCall]
    /\ faultAttemptOutcome' =
        IF Mutation = "fault_attempt_committed" THEN "committed"
        ELSE "faulted"
    /\ canonicalBase' =
        IF Mutation = "mutable_base" THEN Append(canonicalBase, FaultCall)
        ELSE canonicalBase
    /\ e3Image' =
        IF Mutation = "fault_attempt_committed"
          THEN Append(e3Image, FaultCall) ELSE e3Image
    /\ commitLog' =
        IF Mutation = "fault_attempt_committed"
          THEN Append(commitLog, FaultCall) ELSE commitLog
    /\ commitEpoch' =
        IF Mutation = "fault_attempt_committed"
          THEN [commitEpoch EXCEPT ![FaultCall] = boundEpoch[FaultCall]]
          ELSE commitEpoch
    /\ deltaLog' =
        IF Mutation = "fault_attempt_committed"
          THEN Append(deltaLog, FaultCall) ELSE deltaLog
    /\ UNCHANGED
        << activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           recoveryPrepared, logPrepared, e4Resource, admissionOpen,
           raceWindowExposed, boundProvider, boundEpoch, acquireId,
           acquireKind, acquireOrder, raceAcquireLog, nextAcquireId,
           fenceAcquireCount, frozenDelta, backpressureLog, replayIndex,
           e4Image, e4ReadyWitness, retryCount, retryInvocation,
           retryProvider, retryEpoch, retryAcquireId >>

OpenRaceWindow ==
    /\ phase = "marker_written"
    /\ forensicWritten
    /\ admissionOpen
    /\ phase' = "race_open"
    /\ raceWindowExposed' = TRUE
    /\ UNCHANGED
        << activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, callState, boundProvider, boundEpoch, acquireId,
           acquireKind, acquireOrder, raceAcquireLog, nextAcquireId,
           fenceAcquireCount, execOwner, e3Image, commitLog, commitEpoch,
           deltaLog, frozenDelta, backpressureLog, forensicWritten,
           forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryCount, retryInvocation, retryProvider, retryEpoch,
           retryAcquireId >>

FenceAdmissions ==
    /\ \/ phase = "race_open"
       \/ /\ Mutation = "fence_before_race"
          /\ phase = "marker_written"
    /\ forensicWritten
    /\ phase' = "fenced"
    /\ admissionOpen' = FALSE
    /\ fenceAcquireCount' = Len(acquireOrder)
    /\ UNCHANGED
        << activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           raceWindowExposed, callState, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, execOwner, e3Image, commitLog, commitEpoch,
           deltaLog, frozenDelta, backpressureLog, forensicWritten,
           forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryCount, retryInvocation, retryProvider, retryEpoch,
           retryAcquireId >>

(***************************************************************************
 * Drain freezes successful E3 commits only after every admitted E3 token  *
 * has either committed, released, or produced the one private fault.      *
 *************************************************************************)
DrainTokens ==
    /\ phase = "fenced"
    /\ execOwner = NoCall
    /\ \A c \in SeqElements(acquireOrder) :
          callState[c] \in {"committed", "released", "faulted"}
    /\ callState[FaultCall] = "faulted"
    /\ phase' = "drained"
    /\ frozenDelta' = deltaLog
    /\ UNCHANGED
        << activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, callState, boundProvider,
           boundEpoch, acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, execOwner, e3Image, commitLog,
           commitEpoch, deltaLog, backpressureLog, forensicWritten,
           forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryCount, retryInvocation, retryProvider, retryEpoch,
           retryAcquireId >>

BeginE4Rebuild ==
    /\ phase = "drained"
    /\ recoveryPrepared
    /\ logPrepared
    /\ e4Resource = "private"
    /\ phase' = "rebuilding"
    /\ e4Resource' = "building"
    /\ replayIndex' = 0
    /\ e4Image' = canonicalBase
    /\ UNCHANGED
        << activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, admissionOpen,
           raceWindowExposed, callState, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, execOwner, e3Image, commitLog,
           commitEpoch, deltaLog, frozenDelta, backpressureLog,
           forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, e4ReadyWitness, retryCount,
           retryInvocation, retryProvider, retryEpoch, retryAcquireId >>

ReplayOneDelta ==
    /\ phase = "rebuilding"
    /\ e4Resource = "building"
    /\ replayIndex < Len(frozenDelta)
    /\ replayIndex' = replayIndex + 1
    /\ e4Image' = Append(e4Image, frozenDelta[replayIndex + 1])
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, callState, boundProvider,
           boundEpoch, acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, execOwner, e3Image, commitLog,
           commitEpoch, deltaLog, frozenDelta, backpressureLog,
           forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, e4ReadyWitness, retryCount,
           retryInvocation, retryProvider, retryEpoch, retryAcquireId >>

MarkE4Ready ==
    /\ phase = "rebuilding"
    /\ replayIndex = Len(frozenDelta)
    /\ e4Image = canonicalBase \o frozenDelta
    /\ phase' = "ready"
    /\ e4Resource' = "ready"
    /\ e4ReadyWitness' = TRUE
    /\ UNCHANGED
        << activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, admissionOpen,
           raceWindowExposed, callState, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, execOwner, e3Image, commitLog,
           commitEpoch, deltaLog, frozenDelta, backpressureLog,
           forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, retryCount,
           retryInvocation, retryProvider, retryEpoch, retryAcquireId >>

PublishE4 ==
    /\ phase = "ready"
    /\ activeProvider = "e3"
    /\ recoveryPrepared
    /\ e4Resource = "ready"
    /\ e4ReadyWitness
    /\ replayIndex = Len(frozenDelta)
    /\ e4Image = canonicalBase \o frozenDelta
    /\ epoch < MaxEpoch
    /\ phase' = "published"
    /\ activeProvider' = "e4"
    /\ epoch' = IF Mutation = "stale_epoch" THEN epoch ELSE epoch + 1
    /\ epochHistory' =
        Append(epochHistory,
               IF Mutation = "stale_epoch" THEN epoch ELSE epoch + 1)
    /\ e4Epoch' = IF Mutation = "stale_epoch" THEN epoch ELSE epoch + 1
    /\ e4Resource' = "published"
    /\ callState' = [callState EXCEPT ![FaultCall] = "retry_pending"]
    /\ UNCHANGED
        << e3Epoch, canonicalBase, recoveryPrepared, logPrepared,
           admissionOpen, raceWindowExposed, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, execOwner, e3Image, commitLog,
           commitEpoch, deltaLog, frozenDelta, backpressureLog,
           forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryCount, retryInvocation, retryProvider, retryEpoch,
           retryAcquireId >>

PublishUnpreparedE4Mutant ==
    /\ Mutation = "publish_unprepared_e4"
    /\ phase \in {"drained", "rebuilding"}
    /\ activeProvider = "e3"
    /\ ~e4ReadyWitness
    /\ epoch < MaxEpoch
    /\ phase' = "published"
    /\ activeProvider' = "e4"
    /\ epoch' = epoch + 1
    /\ epochHistory' = Append(epochHistory, epoch + 1)
    /\ e4Epoch' = epoch + 1
    /\ e4Resource' = "published"
    /\ callState' = [callState EXCEPT ![FaultCall] = "retry_pending"]
    /\ UNCHANGED
        << e3Epoch, canonicalBase, recoveryPrepared, logPrepared,
           admissionOpen, raceWindowExposed, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, execOwner, e3Image, commitLog,
           commitEpoch, deltaLog, frozenDelta, backpressureLog,
           forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryCount, retryInvocation, retryProvider, retryEpoch,
           retryAcquireId >>

(***************************************************************************
 * The retry is the same invocation, but it receives a fresh E4 binding and *
 * acquire ID before entering the execution mutex.                          *
 *************************************************************************)
AcquireRetry ==
    /\ phase = "published"
    /\ activeProvider = "e4"
    /\ callState[FaultCall] = "retry_pending"
    /\ retryCount[FaultCall] = 0
    /\ nextAcquireId <= MaxAllAcquires
    /\ callState' = [callState EXCEPT ![FaultCall] = "retry_bound"]
    /\ retryCount' = [retryCount EXCEPT ![FaultCall] = 1]
    /\ retryInvocation' =
        [retryInvocation EXCEPT ![FaultCall] = FaultCall]
    /\ retryProvider' = activeProvider
    /\ retryEpoch' = epoch
    /\ retryAcquireId' = nextAcquireId
    /\ nextAcquireId' = nextAcquireId + 1
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           fenceAcquireCount, execOwner, e3Image, commitLog, commitEpoch,
           deltaLog, frozenDelta, backpressureLog, forensicWritten,
           forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness >>

EnterRetryMutex ==
    /\ phase = "published"
    /\ callState[FaultCall] = "retry_bound"
    /\ retryCount[FaultCall] = 1
    /\ retryInvocation[FaultCall] = FaultCall
    /\ retryProvider = "e4"
    /\ retryEpoch = e4Epoch
    /\ retryAcquireId > fenceAcquireCount
    /\ execOwner = NoCall
    /\ callState' = [callState EXCEPT ![FaultCall] = "retry_executing"]
    /\ execOwner' = FaultCall
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, e3Image, commitLog,
           commitEpoch, deltaLog, frozenDelta, backpressureLog,
           forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryCount, retryInvocation, retryProvider, retryEpoch,
           retryAcquireId >>

CommitRetry ==
    /\ phase = "published"
    /\ activeProvider = "e4"
    /\ callState[FaultCall] = "retry_executing"
    /\ execOwner = FaultCall
    /\ retryCount[FaultCall] = 1
    /\ retryInvocation[FaultCall] = FaultCall
    /\ retryProvider = "e4"
    /\ retryEpoch = e4Epoch
    /\ callState' = [callState EXCEPT ![FaultCall] = "committed"]
    /\ execOwner' = NoCall
    /\ e4Image' = Append(e4Image, FaultCall)
    /\ commitLog' = Append(commitLog, FaultCall)
    /\ commitEpoch' = [commitEpoch EXCEPT ![FaultCall] = e4Epoch]
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, boundProvider, boundEpoch,
           acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, e3Image, deltaLog,
           frozenDelta, backpressureLog, forensicWritten, forensicCall,
           forensicEpoch, forensicAcquireId, faultAttemptOutcome,
           replayIndex, e4ReadyWitness, retryCount, retryInvocation,
           retryProvider, retryEpoch, retryAcquireId >>

AcquireSecondRetryMutant ==
    /\ Mutation = "double_retry"
    /\ phase = "published"
    /\ retryCount[FaultCall] = 1
    /\ callState[FaultCall] \in
          {"retry_bound", "retry_executing", "committed"}
    /\ retryCount' = [retryCount EXCEPT ![FaultCall] = 2]
    /\ UNCHANGED
        << phase, activeProvider, epoch, epochHistory, e3Epoch, e4Epoch,
           canonicalBase, recoveryPrepared, logPrepared, e4Resource,
           admissionOpen, raceWindowExposed, callState, boundProvider,
           boundEpoch, acquireId, acquireKind, acquireOrder, raceAcquireLog,
           nextAcquireId, fenceAcquireCount, execOwner, e3Image, commitLog,
           commitEpoch, deltaLog, frozenDelta, backpressureLog,
           forensicWritten, forensicCall, forensicEpoch, forensicAcquireId,
           faultAttemptOutcome, replayIndex, e4Image, e4ReadyWitness,
           retryInvocation, retryProvider, retryEpoch, retryAcquireId >>

Next ==
    \/ PrepareRecovery
    \/ PublishRecoverableE3
    \/ \E c \in Calls : AcquireBeforeMarker(c)
    \/ \E c \in Calls : AcquireBetweenMutationAndFence(c)
    \/ \E c \in Calls : AcquireAfterFenceMutant(c)
    \/ \E c \in Calls : EnterE3Mutex(c)
    \/ \E c \in Calls : CommitE3(c)
    \/ \E c \in Calls : CommitWhileFullMutant(c)
    \/ \E c \in Calls : BackpressureOnFull(c)
    \/ \E c \in Calls : ReleaseToken(c)
    \/ FaultPrivateMutation
    \/ OpenRaceWindow
    \/ FenceAdmissions
    \/ DrainTokens
    \/ BeginE4Rebuild
    \/ ReplayOneDelta
    \/ MarkE4Ready
    \/ PublishE4
    \/ PublishUnpreparedE4Mutant
    \/ AcquireRetry
    \/ EnterRetryMutex
    \/ CommitRetry
    \/ AcquireSecondRetryMutant

Spec == Init /\ [][Next]_vars

(***************************************************************************
 * Refinement target: control, epochs, failures, reconstruction, and retry  *
 * acquisition all stutter; the only abstract event is one unique commit.  *
 *************************************************************************)
AbstractInit == commitLog = <<>>

AbstractCommit(c) ==
    /\ c \in Calls
    /\ c \notin SeqElements(commitLog)
    /\ commitLog' = Append(commitLog, c)

AbstractNext == \E c \in Calls : AbstractCommit(c)

AbstractHistorySpec ==
    AbstractInit /\ [][AbstractNext]_abstractVars

(***************************************************************************
 * Canonical invariants.                                                    *
 *************************************************************************)
TypeOK ==
    /\ phase \in Phases
    /\ activeProvider \in Providers
    /\ epoch \in 2..MaxEpoch
    /\ epochHistory \in Seq(2..MaxEpoch)
    /\ e3Epoch \in 0..MaxEpoch
    /\ e4Epoch \in 0..MaxEpoch
    /\ canonicalBase \in Seq(Calls \cup {BaseByte})
    /\ recoveryPrepared \in BOOLEAN
    /\ logPrepared \in BOOLEAN
    /\ e4Resource \in ResourceStates
    /\ admissionOpen \in BOOLEAN
    /\ raceWindowExposed \in BOOLEAN
    /\ callState \in [Calls -> CallStates]
    /\ boundProvider \in [Calls -> (Providers \cup {NoProvider})]
    /\ boundEpoch \in [Calls -> 0..MaxEpoch]
    /\ acquireId \in [Calls -> 0..MaxE3Acquires]
    /\ acquireKind \in [Calls -> AcquireKinds]
    /\ acquireOrder \in Seq(Calls)
    /\ raceAcquireLog \in Seq(Calls)
    /\ nextAcquireId \in 1..(MaxAllAcquires + 1)
    /\ fenceAcquireCount \in 0..MaxE3Acquires
    /\ execOwner \in Calls \cup {NoCall}
    /\ e3Image \in Seq(Calls \cup {BaseByte})
    /\ commitLog \in Seq(Calls)
    /\ commitEpoch \in [Calls -> 0..MaxEpoch]
    /\ deltaLog \in Seq(Calls)
    /\ frozenDelta \in Seq(Calls)
    /\ backpressureLog \in Seq(Calls)
    /\ forensicWritten \in BOOLEAN
    /\ forensicCall \in Calls \cup {NoCall}
    /\ forensicEpoch \in 0..MaxEpoch
    /\ forensicAcquireId \in 0..MaxE3Acquires
    /\ faultAttemptOutcome \in FaultOutcomes
    /\ replayIndex \in 0..(LogCapacity + 1)
    /\ e4Image \in Seq(Calls \cup {BaseByte})
    /\ e4ReadyWitness \in BOOLEAN
    /\ retryCount \in [Calls -> 0..2]
    /\ retryInvocation \in [Calls -> (Calls \cup {NoInvocation})]
    /\ retryProvider \in Providers \cup {NoProvider}
    /\ retryEpoch \in 0..MaxEpoch
    /\ retryAcquireId \in 0..MaxAllAcquires

CanonicalBaseImmutable == canonicalBase = BaseImage

RecoverabilityBeforeExposure ==
    /\ phase # "e2" =>
          /\ recoveryPrepared
          /\ logPrepared
          /\ e4Resource # "absent"
    /\ activeProvider \in {"e3", "e4"} =>
          /\ recoveryPrepared
          /\ logPrepared

EpochsFresh ==
    /\ Len(epochHistory) \in 1..3
    /\ epochHistory[1] = 2
    /\ epoch = epochHistory[Len(epochHistory)]
    /\ \A i \in 1..(Len(epochHistory) - 1) :
          epochHistory[i + 1] = epochHistory[i] + 1
    /\ activeProvider = "e2" => epoch = 2
    /\ activeProvider = "e3" =>
          /\ e3Epoch = 3
          /\ epoch = e3Epoch
    /\ activeProvider = "e4" =>
          /\ e4Epoch = e3Epoch + 1
          /\ epoch = e4Epoch

FreshEpochPublication ==
    phase = "published" =>
      /\ e3Epoch = 3
      /\ e4Epoch = 4
      /\ epochHistory = <<2, 3, 4>>

ForensicRaceOrdering ==
    /\ forensicWritten =>
          /\ forensicCall = FaultCall
          /\ forensicEpoch = boundEpoch[FaultCall]
          /\ forensicAcquireId = acquireId[FaultCall]
          /\ faultAttemptOutcome \in {"faulted", "committed"}
    /\ phase \in {"marker_written", "race_open", "fenced", "drained",
                    "rebuilding", "ready", "published"} =>
          forensicWritten
    /\ phase \in {"race_open", "fenced", "drained", "rebuilding",
                    "ready", "published"} => raceWindowExposed

AdmissionFence ==
    /\ NoDuplicates(acquireOrder)
    /\ NoDuplicates(raceAcquireLog)
    /\ \A i \in 1..Len(acquireOrder) :
          /\ acquireId[acquireOrder[i]] = i
          /\ boundProvider[acquireOrder[i]] = "e3"
          /\ boundEpoch[acquireOrder[i]] = e3Epoch
          /\ acquireKind[acquireOrder[i]] \in
                {"before_marker", "between", "post_fence"}
    /\ \A c \in Calls :
          acquireId[c] = 0 <=> c \notin SeqElements(acquireOrder)
    /\ \A c \in SeqElements(raceAcquireLog) :
          acquireKind[c] = "between"
    /\ phase \in {"fenced", "drained", "rebuilding", "ready",
                    "published"} =>
          /\ ~admissionOpen
          /\ fenceAcquireCount = Len(acquireOrder)
          /\ \A c \in SeqElements(acquireOrder) :
                acquireKind[c] # "post_fence"

BindingBeforeMutex ==
    /\ execOwner # NoCall =>
          /\ callState[execOwner] \in {"executing", "retry_executing"}
          /\ IF callState[execOwner] = "executing"
                THEN /\ boundProvider[execOwner] = "e3"
                     /\ boundEpoch[execOwner] = e3Epoch
                     /\ acquireId[execOwner] > 0
                ELSE /\ execOwner = FaultCall
                     /\ retryProvider = "e4"
                     /\ retryEpoch = e4Epoch
                     /\ retryAcquireId > fenceAcquireCount
    /\ \A c \in Calls :
          callState[c] \in {"bound", "executing", "waiting",
                             "released", "faulted"} =>
            /\ boundProvider[c] = "e3"
            /\ boundEpoch[c] = e3Epoch
            /\ acquireId[c] > 0

DeltaCommitExact ==
    /\ NoDuplicates(commitLog)
    /\ NoDuplicates(deltaLog)
    /\ FaultCall \notin SeqElements(deltaLog)
    /\ e3Image = canonicalBase \o deltaLog
    /\ IF callState[FaultCall] = "committed"
          THEN commitLog = frozenDelta \o <<FaultCall>>
          ELSE commitLog = deltaLog
    /\ \A i \in 1..Len(deltaLog) :
          /\ callState[deltaLog[i]] = "committed"
          /\ commitEpoch[deltaLog[i]] = e3Epoch

BoundedLogBackpressure ==
    /\ Len(deltaLog) <= LogCapacity
    /\ NoDuplicates(backpressureLog)
    /\ \A c \in SeqElements(backpressureLog) :
          /\ c \notin SeqElements(deltaLog)
          /\ c \notin SeqElements(commitLog)
          /\ callState[c] \in {"waiting", "released"}

FaultAttemptNeverCommits ==
    /\ faultAttemptOutcome # "committed"
    /\ forensicWritten => faultAttemptOutcome = "faulted"
    /\ FaultCall \notin SeqElements(deltaLog)
    /\ FaultCall \in SeqElements(commitLog) =>
          /\ phase = "published"
          /\ callState[FaultCall] = "committed"
          /\ retryCount[FaultCall] = 1
          /\ commitLog[Len(commitLog)] = FaultCall
          /\ commitEpoch[FaultCall] = e4Epoch

FrozenDeltaAndDrain ==
    /\ phase \in {"drained", "rebuilding", "ready", "published"} =>
          /\ frozenDelta = deltaLog
          /\ \A c \in SeqElements(acquireOrder) :
                IF c = FaultCall
                  THEN callState[c] \in
                         {"faulted", "retry_pending", "retry_bound",
                          "retry_executing", "committed"}
                  ELSE callState[c] \in {"committed", "released"}

RecoveryReplaysExactPrefix ==
    /\ phase = "rebuilding" =>
          /\ replayIndex <= Len(frozenDelta)
          /\ e4Image = canonicalBase \o Prefix(frozenDelta, replayIndex)
    /\ phase = "ready" =>
          /\ replayIndex = Len(frozenDelta)
          /\ e4Image = canonicalBase \o frozenDelta
          /\ e4ReadyWitness

PublicationRequiresPreparedE4 ==
    phase = "published" =>
      /\ recoveryPrepared
      /\ logPrepared
      /\ e4Resource = "published"
      /\ e4ReadyWitness
      /\ replayIndex = Len(frozenDelta)
      /\ IF callState[FaultCall] = "committed"
            THEN e4Image = canonicalBase \o frozenDelta \o <<FaultCall>>
            ELSE e4Image = canonicalBase \o frozenDelta

RetryExactlyOnce ==
    /\ \A c \in Calls : c # FaultCall =>
          /\ retryCount[c] = 0
          /\ retryInvocation[c] = NoInvocation
    /\ retryCount[FaultCall] \in 0..1
    /\ retryCount[FaultCall] = 0 =>
          /\ retryInvocation[FaultCall] = NoInvocation
          /\ retryProvider = NoProvider
          /\ retryEpoch = 0
          /\ retryAcquireId = 0
    /\ retryCount[FaultCall] = 1 =>
          /\ retryInvocation[FaultCall] = FaultCall
          /\ retryProvider = "e4"
          /\ retryEpoch = e4Epoch
          /\ retryAcquireId > fenceAcquireCount
          /\ callState[FaultCall] \in
                {"retry_bound", "retry_executing", "committed"}
    /\ callState[FaultCall] = "committed" =>
          /\ retryCount[FaultCall] = 1
          /\ FaultCall \in SeqElements(commitLog)
          /\ commitLog[Len(commitLog)] = FaultCall

(***************************************************************************
 * Deliberately false predicates used only by reachability configurations. *
 *************************************************************************)
NoRaceAdmissionWitness ==
    ~(/\ phase \in {"fenced", "drained", "rebuilding", "ready",
                      "published"}
      /\ forensicWritten
      /\ raceWindowExposed
      /\ Len(raceAcquireLog) >= 1
      /\ fenceAcquireCount = Len(acquireOrder))

NoFullRecoveryWitness ==
    ~(/\ phase = "published"
      /\ callState[FaultCall] = "committed"
      /\ Len(frozenDelta) = LogCapacity
      /\ Len(raceAcquireLog) >= 1
      /\ Len(backpressureLog) >= 1
      /\ (SeqElements(raceAcquireLog) \cap
           SeqElements(backpressureLog)) # {}
      /\ e4Image = canonicalBase \o frozenDelta \o <<FaultCall>>
      /\ retryCount[FaultCall] = 1
      /\ retryInvocation[FaultCall] = FaultCall
      /\ retryAcquireId > fenceAcquireCount
      /\ epochHistory = <<2, 3, 4>>)

=============================================================================
