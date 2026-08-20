--------------------------- MODULE ProviderSplit ---------------------------
EXTENDS Naturals, Sequences, FiniteSets

(***************************************************************************
 * Bounded safety model for replacing one live read/write provider with an *
 * atomically published reader/writer pair.  The writer is authoritative.  *
 * A write linearizes when the writer commits, but its syscall remains      *
 * pending and reads remain closed until the private reader replica applies *
 * the same ordered delta.  A reader fault after writer commit rebuilds only *
 * the reader and never re-executes the writer.                              *
 *                                                                         *
 * This is a finite protocol/refinement model with no fairness.  It does not *
 * prove the C implementation, kernel memory ordering, signatures, hashing, *
 * the BPF verifier, liveness, or host-reboot durability.  After predecessor *
 * retirement it also models a bounded cold component-graph checkpoint: both *
 * role instances are drained and detached, calls fail closed, and a fresh   *
 * signed pair restores the same abstract object at a new graph epoch.        *
 *************************************************************************)

CONSTANTS
    Writes,
    OldCalls,
    ObjectId,
    NoObject,
    WrongObject,
    MaxEpoch,
    Mutation

Mutations ==
    {"none", "partial_publish", "open_read_lag", "lost_delta",
     "duplicate_replay", "reader_append", "writer_read", "mixed_epoch",
     "wrong_predecessor", "writer_replay_recovery", "retire_before_drain",
     "checkpoint_before_drain", "seal_unequal", "reopen_checkpointed",
     "checkpoint_one_role_live", "restore_one_role", "reuse_checkpoint",
     "resurrect_predecessor",
     "publish_unvalidated_restore", "accept_corrupt_restore",
     "reuse_role_instances"}

ASSUME Writes # {}
ASSUME IsFiniteSet(Writes)
ASSUME OldCalls # {}
ASSUME IsFiniteSet(OldCalls)
ASSUME ObjectId # NoObject
ASSUME ObjectId # WrongObject
ASSUME NoObject # WrongObject
ASSUME MaxEpoch >= 3
ASSUME Mutation \in Mutations

Providers == {"combined", "reader", "writer", "none"}
Phases == {"combined", "prepared", "published", "recovering", "checkpointed"}
WriteStates == {"ready", "returned", "writer_committed"}
Roles == {"none", "read_replica", "append_authority"}
RoleNames == {"reader", "writer"}
Rights == {"read", "append", "admin"}
CheckpointIds == {"none", "checkpoint1"}

Prefix(s, n) == IF n = 0 THEN <<>> ELSE SubSeq(s, 1, n)
SuffixAfter(s, n) == IF n = Len(s) THEN <<>> ELSE SubSeq(s, n + 1, Len(s))
SeqElements(s) == {s[i] : i \in 1..Len(s)}
NoDuplicates(s) ==
    \A i, j \in 1..Len(s) : i # j => s[i] # s[j]

VARIABLES
    phase,
    graphEpoch,
    readEpoch,
    writeEpoch,
    readRoute,
    writeRoute,
    pairPublished,
    pairSigned,
    predecessorValid,
    readerObject,
    writerObject,
    readerRole,
    writerRole,
    readerRights,
    writerRights,
    combinedImage,
    readerImage,
    writerImage,
    splitBase,
    splitDelta,
    splitReplay,
    appHistory,
    postDelta,
    publishFrontier,
    writerFrontier,
    readerFrontier,
    readGateOpen,
    writeState,
    oldAdmissionOpen,
    oldInflight,
    oldRetired,
    oldUseCount,
    oldUseAtRetire,
    readerFaultSeen,
    writerReplayCount,
    checkpointed,
    checkpointId,
    checkpointImage,
    checkpointReaderImage,
    checkpointFrontier,
    checkpointEpoch,
    restoreGeneration,
    checkpointConsumed,
    splitAdmissionOpen,
    roleInflight,
    roleLive,
    roleInstance,
    restoreValidated,
    invalidRestoreRejected,
    lastRead,
    readCount

coldVars ==
    << checkpointed, checkpointId, checkpointImage, checkpointReaderImage,
       checkpointFrontier, checkpointEpoch, restoreGeneration,
       checkpointConsumed, splitAdmissionOpen, roleInflight, roleLive,
       roleInstance, restoreValidated, invalidRestoreRejected >>

legacyVars ==
    << phase, graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
       pairPublished, pairSigned, predecessorValid, readerObject,
       writerObject, readerRole, writerRole, readerRights, writerRights,
       combinedImage, readerImage, writerImage, splitBase, splitDelta,
       splitReplay, appHistory, postDelta, publishFrontier, writerFrontier,
       readerFrontier, readGateOpen, writeState, oldAdmissionOpen,
       oldInflight, oldRetired, oldUseCount, oldUseAtRetire,
       readerFaultSeen, writerReplayCount, lastRead, readCount >>

vars ==
    << phase, graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
       pairPublished, pairSigned, predecessorValid, readerObject,
       writerObject, readerRole, writerRole, readerRights, writerRights,
       combinedImage, readerImage, writerImage, splitBase, splitDelta,
       splitReplay, appHistory, postDelta, publishFrontier, writerFrontier,
       readerFrontier, readGateOpen, writeState, oldAdmissionOpen,
       oldInflight, oldRetired, oldUseCount, oldUseAtRetire,
       readerFaultSeen, writerReplayCount, checkpointed, checkpointId,
       checkpointImage, checkpointReaderImage, checkpointFrontier,
       checkpointEpoch, restoreGeneration, checkpointConsumed,
       splitAdmissionOpen, roleInflight, roleLive, roleInstance,
       restoreValidated, invalidRestoreRejected, lastRead, readCount >>

abstractVars == <<appHistory, lastRead, readCount>>

Init ==
    /\ phase = "combined"
    /\ graphEpoch = 1
    /\ readEpoch = 1
    /\ writeEpoch = 1
    /\ readRoute = "combined"
    /\ writeRoute = "combined"
    /\ pairPublished = FALSE
    /\ pairSigned = FALSE
    /\ predecessorValid = FALSE
    /\ readerObject = NoObject
    /\ writerObject = NoObject
    /\ readerRole = "none"
    /\ writerRole = "none"
    /\ readerRights = {}
    /\ writerRights = {}
    /\ combinedImage = <<>>
    /\ readerImage = <<>>
    /\ writerImage = <<>>
    /\ splitBase = <<>>
    /\ splitDelta = <<>>
    /\ splitReplay = 0
    /\ appHistory = <<>>
    /\ postDelta = <<>>
    /\ publishFrontier = 0
    /\ writerFrontier = 0
    /\ readerFrontier = 0
    /\ readGateOpen = TRUE
    /\ writeState = [w \in Writes |-> "ready"]
    /\ oldAdmissionOpen = TRUE
    /\ oldInflight = {}
    /\ oldRetired = FALSE
    /\ oldUseCount = 0
    /\ oldUseAtRetire = 0
    /\ readerFaultSeen = FALSE
    /\ writerReplayCount = 0
    /\ checkpointed = FALSE
    /\ checkpointId = "none"
    /\ checkpointImage = <<>>
    /\ checkpointReaderImage = <<>>
    /\ checkpointFrontier = 0
    /\ checkpointEpoch = 0
    /\ restoreGeneration = 0
    /\ checkpointConsumed = FALSE
    /\ splitAdmissionOpen = FALSE
    /\ roleInflight = {}
    /\ roleLive = {}
    /\ roleInstance = [r \in RoleNames |-> 0]
    /\ restoreValidated = FALSE
    /\ invalidRestoreRejected = FALSE
    /\ lastRead = <<>>
    /\ readCount = 0

(***************************************************************************
 * Writes through the predecessor may continue while the two private       *
 * candidates are copied.  Every post-copy predecessor write is captured   *
 * in splitDelta and replayed to both candidates before publication.        *
 *************************************************************************)
CombinedAppend(w) ==
    /\ w \in Writes
    /\ phase \in {"combined", "prepared"}
    /\ oldAdmissionOpen
    /\ writeState[w] = "ready"
    /\ combinedImage' = Append(combinedImage, w)
    /\ appHistory' = Append(appHistory, w)
    /\ splitDelta' =
        IF phase = "prepared" THEN Append(splitDelta, w) ELSE splitDelta
    /\ writeState' = [writeState EXCEPT ![w] = "returned"]
    /\ UNCHANGED
        << phase, graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, pairSigned, predecessorValid, readerObject,
           writerObject, readerRole, writerRole, readerRights, writerRights,
           readerImage, writerImage, splitBase, splitReplay, postDelta,
           publishFrontier, writerFrontier, readerFrontier, readGateOpen,
           oldAdmissionOpen, oldInflight, oldRetired, oldUseCount,
           oldUseAtRetire, readerFaultSeen, writerReplayCount, lastRead,
           readCount >>
    /\ UNCHANGED coldVars

PrepareSplit ==
    /\ phase = "combined"
    /\ phase' = "prepared"
    /\ pairSigned' = TRUE
    /\ predecessorValid' = TRUE
    /\ readerObject' = ObjectId
    /\ writerObject' = ObjectId
    /\ readerRole' = "read_replica"
    /\ writerRole' = "append_authority"
    /\ readerRights' =
        IF Mutation = "reader_append" THEN {"read", "append"}
        ELSE {"read"}
    /\ writerRights' =
        IF Mutation = "writer_read" THEN {"read", "append"}
        ELSE {"append"}
    /\ readerImage' = combinedImage
    /\ writerImage' = combinedImage
    /\ splitBase' = combinedImage
    /\ splitDelta' = <<>>
    /\ splitReplay' = 0
    /\ roleLive' = RoleNames
    /\ roleInstance' = [r \in RoleNames |-> 1]
    /\ UNCHANGED
        << graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, combinedImage, appHistory, postDelta,
           publishFrontier, writerFrontier, readerFrontier, readGateOpen,
           writeState, oldAdmissionOpen, oldInflight, oldRetired,
           oldUseCount, oldUseAtRetire, readerFaultSeen, writerReplayCount,
           lastRead, readCount >>
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointFrontier, checkpointEpoch,
           restoreGeneration, checkpointConsumed, splitAdmissionOpen,
           roleInflight, restoreValidated, invalidRestoreRejected >>

ReplaySplitDelta ==
    /\ phase = "prepared"
    /\ splitReplay < Len(splitDelta)
    /\ splitReplay' = splitReplay + 1
    /\ readerImage' = Append(readerImage, splitDelta[splitReplay + 1])
    /\ writerImage' = Append(writerImage, splitDelta[splitReplay + 1])
    /\ UNCHANGED
        << phase, graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, pairSigned, predecessorValid, readerObject,
           writerObject, readerRole, writerRole, readerRights, writerRights,
           combinedImage, splitBase, splitDelta, appHistory, postDelta,
           publishFrontier, writerFrontier, readerFrontier, readGateOpen,
           writeState, oldAdmissionOpen, oldInflight, oldRetired,
           oldUseCount, oldUseAtRetire, readerFaultSeen, writerReplayCount,
           lastRead, readCount >>
    /\ UNCHANGED coldVars

AcquireOld(c) ==
    /\ c \in OldCalls
    /\ phase = "prepared"
    /\ oldAdmissionOpen
    /\ oldUseCount + Cardinality(oldInflight) < Cardinality(OldCalls)
    /\ c \notin oldInflight
    /\ oldInflight' = oldInflight \cup {c}
    /\ UNCHANGED
        << phase, graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, pairSigned, predecessorValid, readerObject,
           writerObject, readerRole, writerRole, readerRights, writerRights,
           combinedImage, readerImage, writerImage, splitBase, splitDelta,
           splitReplay, appHistory, postDelta, publishFrontier,
           writerFrontier, readerFrontier, readGateOpen, writeState,
           oldAdmissionOpen, oldRetired, oldUseCount, oldUseAtRetire,
           readerFaultSeen, writerReplayCount, lastRead, readCount >>
    /\ UNCHANGED coldVars

CompleteOld(c) ==
    /\ c \in oldInflight
    /\ ~oldRetired
    /\ oldInflight' = oldInflight \ {c}
    /\ oldUseCount' = oldUseCount + 1
    /\ UNCHANGED
        << phase, graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, pairSigned, predecessorValid, readerObject,
           writerObject, readerRole, writerRole, readerRights, writerRights,
           combinedImage, readerImage, writerImage, splitBase, splitDelta,
           splitReplay, appHistory, postDelta, publishFrontier,
           writerFrontier, readerFrontier, readGateOpen, writeState,
           oldAdmissionOpen, oldRetired, oldUseAtRetire, readerFaultSeen,
           writerReplayCount, lastRead, readCount >>
    /\ UNCHANGED coldVars

(***************************************************************************
 * One transition publishes both role bindings and their common graph      *
 * epoch.  The partial and mixed-epoch branches are executable mutants.     *
 *************************************************************************)
PublishPair ==
    /\ phase = "prepared"
    /\ splitReplay = Len(splitDelta)
    /\ readerImage = combinedImage
    /\ writerImage = combinedImage
    /\ pairSigned
    /\ phase' = "published"
    /\ graphEpoch' = 2
    /\ readEpoch' = 2
    /\ writeEpoch' = IF Mutation = "mixed_epoch" THEN 1 ELSE 2
    /\ readRoute' = "reader"
    /\ writeRoute' =
        IF Mutation = "partial_publish" THEN "combined" ELSE "writer"
    /\ pairPublished' = TRUE
    /\ predecessorValid' = (Mutation # "wrong_predecessor")
    /\ writerFrontier' = Len(appHistory)
    /\ readerFrontier' = Len(appHistory)
    /\ publishFrontier' = Len(appHistory)
    /\ postDelta' = <<>>
    /\ readGateOpen' = TRUE
    /\ oldAdmissionOpen' = FALSE
    /\ splitAdmissionOpen' = TRUE
    /\ UNCHANGED
        << pairSigned, readerObject, writerObject, readerRole, writerRole,
           readerRights, writerRights, combinedImage, readerImage,
           writerImage, splitBase, splitDelta, splitReplay, appHistory,
           writeState, oldInflight, oldRetired, oldUseCount,
           oldUseAtRetire, readerFaultSeen, writerReplayCount, lastRead,
           readCount >>
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointFrontier, checkpointEpoch,
           restoreGeneration, checkpointConsumed, roleInflight, roleLive,
           roleInstance, restoreValidated, invalidRestoreRejected >>

(***************************************************************************
 * The writer commit is the abstract append.  The read gate closes in the  *
 * same transition.  At most one write waits for reader acknowledgement in *
 * this deliberately small model.                                          *
 *************************************************************************)
WriterCommit(w) ==
    /\ w \in Writes
    /\ phase = "published"
    /\ pairPublished
    /\ splitAdmissionOpen
    /\ "writer" \in roleLive
    /\ writeRoute = "writer"
    /\ writeState[w] = "ready"
    /\ \A x \in Writes : writeState[x] # "writer_committed"
    /\ writerImage' = Append(writerImage, w)
    /\ appHistory' = Append(appHistory, w)
    /\ postDelta' =
        IF Mutation = "lost_delta" THEN postDelta ELSE Append(postDelta, w)
    /\ writerFrontier' = writerFrontier + 1
    /\ readGateOpen' = (Mutation = "open_read_lag")
    /\ writeState' = [writeState EXCEPT ![w] = "writer_committed"]
    /\ UNCHANGED
        << phase, graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, pairSigned, predecessorValid, readerObject,
           writerObject, readerRole, writerRole, readerRights, writerRights,
           combinedImage, readerImage, splitBase, splitDelta, splitReplay,
           publishFrontier, readerFrontier, oldAdmissionOpen, oldInflight,
           oldRetired, oldUseCount, oldUseAtRetire, readerFaultSeen,
           writerReplayCount, lastRead, readCount >>
    /\ UNCHANGED coldVars

ReaderApply(w) ==
    /\ w \in Writes
    /\ phase = "published"
    /\ "reader" \in roleLive
    /\ writeState[w] = "writer_committed"
    /\ readerFrontier < writerFrontier
    /\ readerFrontier - publishFrontier < Len(postDelta)
    /\ postDelta[readerFrontier - publishFrontier + 1] = w
    /\ readerImage' =
        IF Mutation = "duplicate_replay"
          THEN readerImage \o <<w, w>> ELSE Append(readerImage, w)
    /\ readerFrontier' = readerFrontier + 1
    /\ readGateOpen' = (readerFrontier + 1 = writerFrontier)
    /\ writeState' = [writeState EXCEPT ![w] = "returned"]
    /\ UNCHANGED
        << phase, graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, pairSigned, predecessorValid, readerObject,
           writerObject, readerRole, writerRole, readerRights, writerRights,
           combinedImage, writerImage, splitBase, splitDelta, splitReplay,
           appHistory, postDelta, publishFrontier, writerFrontier,
           oldAdmissionOpen, oldInflight, oldRetired, oldUseCount,
           oldUseAtRetire, readerFaultSeen, writerReplayCount, lastRead,
           readCount >>
    /\ UNCHANGED coldVars

(***************************************************************************
 * A fault after writer commit discards only the reader replica.  Recovery  *
 * starts from the publication image and consumes the retained postDelta.   *
 *************************************************************************)
FaultReader(w) ==
    /\ w \in Writes
    /\ phase = "published"
    /\ roleLive = RoleNames
    /\ writeState[w] = "writer_committed"
    /\ readerFrontier < writerFrontier
    /\ phase' = "recovering"
    /\ readerImage' = Prefix(appHistory, publishFrontier)
    /\ readerFrontier' = publishFrontier
    /\ readGateOpen' = FALSE
    /\ readerFaultSeen' = TRUE
    /\ writerReplayCount' =
        IF Mutation = "writer_replay_recovery" THEN writerReplayCount + 1
        ELSE writerReplayCount
    /\ writerImage' =
        IF Mutation = "writer_replay_recovery" THEN Append(writerImage, w)
        ELSE writerImage
    /\ UNCHANGED
        << graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, pairSigned, predecessorValid, readerObject,
           writerObject, readerRole, writerRole, readerRights, writerRights,
           combinedImage, splitBase, splitDelta, splitReplay, appHistory,
           postDelta, publishFrontier, writerFrontier, writeState,
           oldAdmissionOpen, oldInflight, oldRetired, oldUseCount,
           oldUseAtRetire, lastRead, readCount >>
    /\ UNCHANGED coldVars

RecoverReaderOne(w) ==
    /\ w \in Writes
    /\ phase = "recovering"
    /\ roleLive = RoleNames
    /\ writeState[w] = "writer_committed"
    /\ readerFrontier < writerFrontier
    /\ readerFrontier - publishFrontier < Len(postDelta)
    /\ postDelta[readerFrontier - publishFrontier + 1] = w
    /\ readerImage' = Append(readerImage, w)
    /\ readerFrontier' = readerFrontier + 1
    /\ phase' =
        IF readerFrontier + 1 = writerFrontier THEN "published"
        ELSE "recovering"
    /\ readGateOpen' = (readerFrontier + 1 = writerFrontier)
    /\ writeState' =
        IF readerFrontier + 1 = writerFrontier
          THEN [writeState EXCEPT ![w] = "returned"] ELSE writeState
    /\ UNCHANGED
        << graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, pairSigned, predecessorValid, readerObject,
           writerObject, readerRole, writerRole, readerRights, writerRights,
           combinedImage, writerImage, splitBase, splitDelta, splitReplay,
           appHistory, postDelta, publishFrontier, writerFrontier,
           oldAdmissionOpen, oldInflight, oldRetired, oldUseCount,
           oldUseAtRetire, readerFaultSeen, writerReplayCount, lastRead,
           readCount >>
    /\ UNCHANGED coldVars

ReadObserve ==
    /\ phase \in {"combined", "prepared", "published"}
    /\ readGateOpen
    /\ (pairPublished => /\ splitAdmissionOpen /\ "reader" \in roleLive)
    /\ readCount = 0
    /\ lastRead' = IF pairPublished THEN readerImage ELSE combinedImage
    /\ readCount' = readCount + 1
    /\ UNCHANGED
        << phase, graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, pairSigned, predecessorValid, readerObject,
           writerObject, readerRole, writerRole, readerRights, writerRights,
           combinedImage, readerImage, writerImage, splitBase, splitDelta,
           splitReplay, appHistory, postDelta, publishFrontier,
           writerFrontier, readerFrontier, readGateOpen, writeState,
           oldAdmissionOpen, oldInflight, oldRetired, oldUseCount,
           oldUseAtRetire, readerFaultSeen, writerReplayCount >>
    /\ UNCHANGED coldVars

RetireOld ==
    /\ phase = "published"
    /\ ~oldRetired
    /\ pairPublished
    /\ \/ oldInflight = {}
       \/ /\ Mutation = "retire_before_drain"
          /\ oldInflight # {}
    /\ oldRetired' = TRUE
    /\ oldUseAtRetire' = oldUseCount
    /\ UNCHANGED
        << phase, graphEpoch, readEpoch, writeEpoch, readRoute, writeRoute,
           pairPublished, pairSigned, predecessorValid, readerObject,
           writerObject, readerRole, writerRole, readerRights, writerRights,
           combinedImage, readerImage, writerImage, splitBase, splitDelta,
           splitReplay, appHistory, postDelta, publishFrontier,
           writerFrontier, readerFrontier, readGateOpen, writeState,
           oldAdmissionOpen, oldInflight, oldUseCount, readerFaultSeen,
           writerReplayCount, lastRead, readCount >>
    /\ UNCHANGED coldVars

(***************************************************************************
 * Calls through the split graph acquire a role-generation token before     *
 * execution.  Checkpoint seal closes admission and drains these tokens      *
 * before either role instance can be detached.                              *
 *************************************************************************)
AcquireRole(c) ==
    /\ c \in OldCalls
    /\ phase = "published"
    /\ pairPublished
    /\ splitAdmissionOpen
    /\ roleLive = RoleNames
    /\ c \notin roleInflight
    /\ roleInflight' = roleInflight \cup {c}
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointFrontier, checkpointEpoch,
           restoreGeneration, checkpointConsumed, splitAdmissionOpen,
           roleLive, roleInstance, restoreValidated,
           invalidRestoreRejected >>

CompleteRole(c) ==
    /\ c \in roleInflight
    /\ roleInflight' = roleInflight \ {c}
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointFrontier, checkpointEpoch,
           restoreGeneration, checkpointConsumed, splitAdmissionOpen,
           roleLive, roleInstance, restoreValidated,
           invalidRestoreRejected >>

(***************************************************************************
 * Seal is the cold-stop linearization point.  The canonical branch accepts *
 * only synchronized roles with no acquired call, copies their common image,*
 * closes operation admission, and detaches both executable instances.       *
 *************************************************************************)
SealCheckpoint ==
    /\ phase = "published"
    /\ pairPublished
    /\ oldRetired
    /\ checkpointId = "none"
    /\ restoreGeneration = 0
    /\ roleLive = RoleNames
    /\ IF Mutation = "seal_unequal"
          THEN /\ readerFrontier < writerFrontier
               /\ readerImage # writerImage
          ELSE /\ readerFrontier = writerFrontier
               /\ readerImage = writerImage
    /\ IF Mutation = "checkpoint_before_drain"
          THEN roleInflight # {}
          ELSE roleInflight = {}
    /\ phase' = "checkpointed"
    /\ readRoute' = "none"
    /\ writeRoute' = "none"
    /\ pairPublished' = FALSE
    /\ readGateOpen' = FALSE
    /\ checkpointed' = TRUE
    /\ checkpointId' = "checkpoint1"
    /\ checkpointImage' = writerImage
    /\ checkpointReaderImage' = readerImage
    /\ checkpointFrontier' = writerFrontier
    /\ checkpointEpoch' = graphEpoch
    /\ checkpointConsumed' = FALSE
    /\ splitAdmissionOpen' = (Mutation = "reopen_checkpointed")
    /\ roleLive' =
        IF Mutation = "checkpoint_one_role_live" THEN {"writer"} ELSE {}
    /\ restoreValidated' = FALSE
    /\ invalidRestoreRejected' = FALSE
    /\ UNCHANGED
        << graphEpoch, readEpoch, writeEpoch, pairSigned, predecessorValid,
           readerObject, writerObject, readerRole, writerRole, readerRights,
           writerRights, combinedImage, readerImage, writerImage, splitBase,
           splitDelta, splitReplay, appHistory, postDelta, publishFrontier,
           writerFrontier, readerFrontier, writeState, oldAdmissionOpen,
           oldInflight, oldRetired, oldUseCount, oldUseAtRetire,
           readerFaultSeen, writerReplayCount, restoreGeneration,
           roleInflight, roleInstance, lastRead, readCount >>

(***************************************************************************
 * An invalid or mixed record is observable as a rejected restore attempt,  *
 * but changes no route, executable provider, or abstract object state.      *
 *************************************************************************)
RejectInvalidRestore ==
    /\ phase = "checkpointed"
    /\ checkpointed
    /\ ~checkpointConsumed
    /\ ~invalidRestoreRejected
    /\ invalidRestoreRejected' = TRUE
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointFrontier, checkpointEpoch,
           restoreGeneration, checkpointConsumed, splitAdmissionOpen,
           roleInflight, roleLive, roleInstance, restoreValidated >>

RestorePairImage(restoredImage, validated, liveRoles, instances,
                 predecessorStillRetired) ==
    /\ phase = "checkpointed"
    /\ checkpointed
    /\ checkpointId = "checkpoint1"
    /\ ~checkpointConsumed
    /\ restoreGeneration = 0
    /\ checkpointEpoch = graphEpoch
    /\ graphEpoch + 1 <= MaxEpoch
    /\ phase' = "published"
    /\ graphEpoch' = graphEpoch + 1
    /\ readEpoch' = graphEpoch + 1
    /\ writeEpoch' = graphEpoch + 1
    /\ readRoute' = "reader"
    /\ writeRoute' = "writer"
    /\ pairPublished' = TRUE
    /\ readerImage' = restoredImage
    /\ writerImage' = restoredImage
    /\ splitBase' = checkpointImage
    /\ splitDelta' = <<>>
    /\ splitReplay' = 0
    /\ postDelta' = <<>>
    /\ publishFrontier' = checkpointFrontier
    /\ writerFrontier' = checkpointFrontier
    /\ readerFrontier' = checkpointFrontier
    /\ readGateOpen' = TRUE
    /\ oldRetired' = predecessorStillRetired
    /\ checkpointed' = FALSE
    /\ restoreGeneration' = 1
    /\ checkpointConsumed' = TRUE
    /\ splitAdmissionOpen' = TRUE
    /\ roleInflight' = {}
    /\ roleLive' = liveRoles
    /\ roleInstance' = instances
    /\ restoreValidated' = validated
    /\ invalidRestoreRejected' = FALSE
    /\ UNCHANGED
        << pairSigned, predecessorValid, readerObject, writerObject,
           readerRole, writerRole, readerRights, writerRights, combinedImage,
           appHistory, writeState, oldAdmissionOpen, oldInflight,
           oldUseCount, oldUseAtRetire, readerFaultSeen, writerReplayCount,
           checkpointId, checkpointImage, checkpointReaderImage,
           checkpointFrontier, checkpointEpoch, lastRead, readCount >>

RestorePair ==
    RestorePairImage(
        checkpointImage,
        Mutation # "publish_unvalidated_restore",
        IF Mutation = "restore_one_role" THEN {"reader"} ELSE RoleNames,
        IF Mutation = "reuse_role_instances"
          THEN roleInstance ELSE [r \in RoleNames |-> 2],
        Mutation # "resurrect_predecessor")

AcceptCorruptRestoreMutant ==
    /\ Mutation = "accept_corrupt_restore"
    /\ Len(checkpointImage) > 0
    /\ RestorePairImage(
        Prefix(checkpointImage, Len(checkpointImage) - 1),
        FALSE, RoleNames, [r \in RoleNames |-> 2], TRUE)

ReuseCheckpointMutant ==
    /\ Mutation = "reuse_checkpoint"
    /\ checkpointConsumed
    /\ phase = "published"
    /\ checkpointed' = TRUE
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointId, checkpointImage, checkpointReaderImage,
           checkpointFrontier, checkpointEpoch, restoreGeneration,
           checkpointConsumed, splitAdmissionOpen, roleInflight, roleLive,
           roleInstance, restoreValidated, invalidRestoreRejected >>

Next ==
    \/ \E w \in Writes : CombinedAppend(w)
    \/ PrepareSplit
    \/ ReplaySplitDelta
    \/ \E c \in OldCalls : AcquireOld(c)
    \/ \E c \in OldCalls : CompleteOld(c)
    \/ PublishPair
    \/ \E w \in Writes : WriterCommit(w)
    \/ \E w \in Writes : ReaderApply(w)
    \/ \E w \in Writes : FaultReader(w)
    \/ \E w \in Writes : RecoverReaderOne(w)
    \/ ReadObserve
    \/ RetireOld
    \/ \E c \in OldCalls : AcquireRole(c)
    \/ \E c \in OldCalls : CompleteRole(c)
    \/ SealCheckpoint
    \/ RejectInvalidRestore
    \/ RestorePair
    \/ AcceptCorruptRestoreMutant
    \/ ReuseCheckpointMutant

Spec == Init /\ [][Next]_vars

(***************************************************************************
 * Abstract object: each unique append extends one sequential history; a   *
 * read returns exactly that history.  All graph/replay/recovery/retirement *
 * actions project to stuttering steps.                                    *
 *************************************************************************)
AbstractInit ==
    /\ appHistory = <<>>
    /\ lastRead = <<>>
    /\ readCount = 0

AbstractAppend(w) ==
    /\ w \in Writes
    /\ w \notin SeqElements(appHistory)
    /\ appHistory' = Append(appHistory, w)
    /\ UNCHANGED <<lastRead, readCount>>

AbstractRead ==
    /\ lastRead' = appHistory
    /\ readCount' = readCount + 1
    /\ UNCHANGED appHistory

AbstractNext ==
    \/ \E w \in Writes : AbstractAppend(w)
    \/ AbstractRead

AbstractTraceSpec == AbstractInit /\ [][AbstractNext]_abstractVars

(***************************************************************************
 * Canonical invariants.                                                    *
 *************************************************************************)
TypeOK ==
    /\ phase \in Phases
    /\ graphEpoch \in 1..MaxEpoch
    /\ readEpoch \in 1..MaxEpoch
    /\ writeEpoch \in 1..MaxEpoch
    /\ readRoute \in Providers
    /\ writeRoute \in Providers
    /\ pairPublished \in BOOLEAN
    /\ pairSigned \in BOOLEAN
    /\ predecessorValid \in BOOLEAN
    /\ readerObject \in {ObjectId, NoObject, WrongObject}
    /\ writerObject \in {ObjectId, NoObject, WrongObject}
    /\ readerRole \in Roles
    /\ writerRole \in Roles
    /\ readerRights \subseteq Rights
    /\ writerRights \subseteq Rights
    /\ combinedImage \in Seq(Writes)
    /\ readerImage \in Seq(Writes)
    /\ writerImage \in Seq(Writes)
    /\ splitBase \in Seq(Writes)
    /\ splitDelta \in Seq(Writes)
    /\ splitReplay \in 0..Cardinality(Writes)
    /\ appHistory \in Seq(Writes)
    /\ postDelta \in Seq(Writes)
    /\ publishFrontier \in 0..Cardinality(Writes)
    /\ writerFrontier \in 0..Cardinality(Writes)
    /\ readerFrontier \in 0..Cardinality(Writes)
    /\ readGateOpen \in BOOLEAN
    /\ writeState \in [Writes -> WriteStates]
    /\ oldAdmissionOpen \in BOOLEAN
    /\ oldInflight \subseteq OldCalls
    /\ oldRetired \in BOOLEAN
    /\ oldUseCount \in 0..Cardinality(OldCalls)
    /\ oldUseAtRetire \in 0..Cardinality(OldCalls)
    /\ readerFaultSeen \in BOOLEAN
    /\ writerReplayCount \in 0..1
    /\ checkpointed \in BOOLEAN
    /\ checkpointId \in CheckpointIds
    /\ checkpointImage \in Seq(Writes)
    /\ checkpointReaderImage \in Seq(Writes)
    /\ checkpointFrontier \in 0..Cardinality(Writes)
    /\ checkpointEpoch \in 0..MaxEpoch
    /\ restoreGeneration \in 0..1
    /\ checkpointConsumed \in BOOLEAN
    /\ splitAdmissionOpen \in BOOLEAN
    /\ roleInflight \subseteq OldCalls
    /\ roleLive \subseteq RoleNames
    /\ roleInstance \in [RoleNames -> 0..2]
    /\ restoreValidated \in BOOLEAN
    /\ invalidRestoreRejected \in BOOLEAN
    /\ lastRead \in Seq(Writes)
    /\ readCount \in 0..1

StableObjectIdentity ==
    pairPublished =>
      /\ readerObject = ObjectId
      /\ writerObject = ObjectId

AtomicPairPublication ==
    /\ pairPublished <=> phase \in {"published", "recovering"}
    /\ pairPublished =>
          /\ readRoute = "reader"
          /\ writeRoute = "writer"
          /\ ~oldAdmissionOpen
    /\ checkpointed <=> phase = "checkpointed"

SingleEpochRouting ==
    /\ phase \in {"combined", "prepared"} =>
          /\ graphEpoch = 1
          /\ readEpoch = 1
          /\ writeEpoch = 1
    /\ checkpointed =>
          /\ graphEpoch = 2
          /\ readEpoch = graphEpoch
          /\ writeEpoch = graphEpoch
    /\ pairPublished =>
          /\ graphEpoch = restoreGeneration + 2
          /\ readEpoch = graphEpoch
          /\ writeEpoch = graphEpoch

SignedPairPredecessor ==
    pairPublished =>
      /\ pairSigned
      /\ predecessorValid
      /\ readerObject = writerObject
      /\ readerObject = ObjectId

AuthorityConservation ==
    /\ readerRights \subseteq {"read", "append"}
    /\ writerRights \subseteq {"read", "append"}
    /\ (readerRights \cup writerRights) \subseteq {"read", "append"}

RoleSeparation ==
    phase # "combined" =>
      /\ readerRole = "read_replica"
      /\ writerRole = "append_authority"
      /\ readerRights = {"read"}
      /\ writerRights = {"append"}

AuthoritativeTrace ==
    /\ NoDuplicates(appHistory)
    /\ phase \in {"combined", "prepared"} => combinedImage = appHistory
    /\ pairPublished =>
          /\ writerImage = appHistory
          /\ writerFrontier = Len(appHistory)

SplitCatchupExact ==
    phase = "prepared" =>
      /\ combinedImage = splitBase \o splitDelta
      /\ readerImage = splitBase \o Prefix(splitDelta, splitReplay)
      /\ writerImage = splitBase \o Prefix(splitDelta, splitReplay)
      /\ splitReplay <= Len(splitDelta)

DeltaExact ==
    pairPublished =>
      /\ postDelta = SuffixAfter(appHistory, publishFrontier)
      /\ writerImage = splitBase \o splitDelta \o postDelta
      /\ Len(postDelta) = writerFrontier - publishFrontier
      /\ NoDuplicates(postDelta)

ReaderReplayExactlyOnce ==
    pairPublished =>
      /\ publishFrontier <= readerFrontier
      /\ readerFrontier <= writerFrontier
      /\ readerImage = Prefix(appHistory, readerFrontier)

OpenReadCoherence ==
    readGateOpen =>
      /\ readerFrontier = writerFrontier
      /\ readerImage = writerImage

PendingWriteBlocksReturn ==
    \A w \in Writes :
      writeState[w] = "writer_committed" =>
        /\ w \in SeqElements(postDelta)
        /\ readerFrontier < writerFrontier
        /\ ~readGateOpen

NoWriterReplayDuringReaderRecovery == writerReplayCount = 0

RetirementAfterDrain ==
    oldRetired =>
      /\ (pairPublished \/ checkpointed)
      /\ oldInflight = {}
      /\ ~oldAdmissionOpen

NoRetiredProviderUse ==
    oldRetired => oldUseCount = oldUseAtRetire

(***************************************************************************
 * Cold checkpoint/restore obligations.  A checkpoint is a fail-closed      *
 * ghost of the stable object, never an executable fallback.  Restore is a  *
 * stuttering graph rewrite over the abstract history and uses role instance *
 * generation two at graph epoch three.                                     *
 *************************************************************************)
CheckpointClosesCalls ==
    checkpointed =>
      /\ ~pairPublished
      /\ ~splitAdmissionOpen
      /\ ~readGateOpen
      /\ roleInflight = {}

NoProviderLiveWhileCheckpointed ==
    checkpointed =>
      /\ roleLive = {}
      /\ readRoute = "none"
      /\ writeRoute = "none"

NoE4Resurrection ==
    checkpointId # "none" =>
      /\ oldRetired
      /\ ~oldAdmissionOpen

RestorePreservesAbstractState ==
    restoreGeneration = 1 =>
      /\ pairPublished
      /\ checkpointConsumed
      /\ checkpointFrontier = Len(checkpointImage)
      /\ publishFrontier = checkpointFrontier
      /\ splitBase = checkpointImage
      /\ checkpointImage = Prefix(appHistory, checkpointFrontier)
      /\ writerImage = appHistory
      /\ readerImage = Prefix(appHistory, readerFrontier)

RestoreUsesFreshRoleInstances ==
    restoreGeneration = 1 =>
      /\ roleLive = RoleNames
      /\ roleInstance = [r \in RoleNames |-> 2]

CheckpointOneShot ==
    checkpointConsumed =>
      /\ checkpointId = "checkpoint1"
      /\ restoreGeneration = 1
      /\ ~checkpointed

CorruptOrMixedRestoreIsAtomic ==
    /\ checkpointId # "none" =>
          /\ checkpointFrontier = Len(checkpointImage)
          /\ checkpointReaderImage = checkpointImage
          /\ checkpointEpoch = 2
    /\ invalidRestoreRejected =>
          /\ checkpointed
          /\ ~pairPublished
          /\ roleLive = {}
          /\ checkpointImage = appHistory
    /\ restoreGeneration = 1 => restoreValidated

(***************************************************************************
 * Deliberately false invariants used as positive reachability witnesses.   *
 *************************************************************************)
NoSuccessfulSplitWitness ==
    ~(/\ phase = "published"
      /\ pairPublished
      /\ oldRetired
      /\ Len(appHistory) = Cardinality(Writes)
      /\ Len(postDelta) >= 1
      /\ readerFrontier = writerFrontier
      /\ readerImage = writerImage
      /\ readGateOpen)

NoReaderRecoveryWitness ==
    ~(/\ phase = "published"
      /\ pairPublished
      /\ readerFaultSeen
      /\ Len(postDelta) >= 1
      /\ readerFrontier = writerFrontier
      /\ readerImage = writerImage
      /\ readGateOpen
      /\ writerReplayCount = 0)

NoCheckpointRestoreWitness ==
    ~(/\ phase = "published"
      /\ pairPublished
      /\ oldRetired
      /\ checkpointConsumed
      /\ restoreGeneration = 1
      /\ graphEpoch = 3
      /\ roleLive = RoleNames
      /\ roleInstance = [r \in RoleNames |-> 2]
      /\ checkpointFrontier >= 1
      /\ Len(postDelta) >= 1
      /\ readerFrontier = writerFrontier
      /\ readerImage = writerImage
      /\ readGateOpen)

NoRejectedRestoreWitness ==
    ~(/\ phase = "checkpointed"
      /\ checkpointed
      /\ invalidRestoreRejected
      /\ ~splitAdmissionOpen
      /\ roleLive = {}
      /\ checkpointImage = appHistory)

=============================================================================
