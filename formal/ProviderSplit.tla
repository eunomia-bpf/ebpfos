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
     "reuse_role_instances", "wrong_adapter_digest", "unsigned_adapter",
     "wrong_target_schema", "restore_authority_amplification",
     "hot_partial_publish", "hot_publish_without_recheck",
     "hot_reopen_before_commit", "hot_retire_before_drain",
     "hot_authority_amplification"}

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
Schemas == {"none", "split_v1", "split_v2", "wrong_schema"}
ComponentDigests ==
    {"none", "reader_v1", "writer_v1", "reader_v2", "writer_v2"}
AdapterIds == {"none", "split_v1_to_v2"}
AdapterDigests == {"none", "adapter_v1_to_v2", "wrong_adapter"}
TransitionRejectReasons ==
    {"record", "adapter_digest", "adapter_signature", "target_schema",
     "authority"}
ConversionStages == {"idle", "verified", "published"}
ConversionGrantStates == {"fresh", "staged", "consumed"}
HotPublishStages == {"idle", "draining", "committed"}

EmptyConcrete == [schema |-> "none", payload |-> <<>>]
EncodeV1(image) == [schema |-> "split_v1", payload |-> image]
MuV1ToV2(concrete) ==
    [schema |-> "split_v2", payload |-> concrete.payload]
AlphaV1(concrete) ==
    IF concrete.schema = "split_v1" THEN concrete.payload ELSE <<>>
AlphaV2(concrete) ==
    IF concrete.schema = "split_v2" THEN concrete.payload ELSE <<>>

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
    checkpointConcrete,
    checkpointFrontier,
    checkpointEpoch,
    checkpointReaderDigest,
    checkpointWriterDigest,
    restoreGeneration,
    checkpointConsumed,
    restoreConcrete,
    restoredReaderDigest,
    restoredWriterDigest,
    adapterId,
    adapterDigest,
    adapterSigned,
    adapterSourceSchema,
    adapterTargetSchema,
    restoreMapsMutated,
    transitionRejects,
    conversionStage,
    conversionGrantState,
    conversionFailures,
    conversionBurnedPairs,
    conversionSourceConcrete,
    conversionReaderConcrete,
    conversionWriterConcrete,
    conversionEpoch,
    conversionAlphaVerified,
    hotPublishStage,
    hotRollbackSeen,
    hotFailedIdsLive,
    hotStageFrontier,
    hotPublishFrontier,
    hotSourceEpoch,
    hotSourceRechecked,
    hotAdapterExact,
    hotTargetIdentityExact,
    hotAuthorityExact,
    hotOldDispatches,
    hotOldDispatchesAtRetire,
    hotNewDispatches,
    hotOldIdsLive,
    splitAdmissionOpen,
    roleInflight,
    roleLive,
    roleInstance,
    restoreValidated,
    invalidRestoreRejected,
    lastRead,
    readCount

conversionVars ==
    << conversionStage, conversionGrantState, conversionFailures,
       conversionBurnedPairs, conversionSourceConcrete,
       conversionReaderConcrete, conversionWriterConcrete, conversionEpoch,
       conversionAlphaVerified >>

hotVars ==
    << hotPublishStage, hotRollbackSeen, hotFailedIdsLive,
       hotStageFrontier, hotPublishFrontier, hotSourceEpoch,
       hotSourceRechecked, hotAdapterExact, hotTargetIdentityExact,
       hotAuthorityExact, hotOldDispatches, hotOldDispatchesAtRetire,
       hotNewDispatches, hotOldIdsLive >>

coldVars ==
    << checkpointed, checkpointId, checkpointImage, checkpointReaderImage,
       checkpointConcrete, checkpointFrontier, checkpointEpoch,
       checkpointReaderDigest, checkpointWriterDigest, restoreGeneration,
       checkpointConsumed, restoreConcrete, restoredReaderDigest,
       restoredWriterDigest, adapterId, adapterDigest, adapterSigned,
       adapterSourceSchema, adapterTargetSchema, restoreMapsMutated,
       transitionRejects, conversionStage, conversionGrantState,
       conversionFailures, conversionBurnedPairs, conversionSourceConcrete,
       conversionReaderConcrete, conversionWriterConcrete, conversionEpoch,
       conversionAlphaVerified, hotPublishStage, hotRollbackSeen,
       hotFailedIdsLive, hotStageFrontier, hotPublishFrontier,
       hotSourceEpoch, hotSourceRechecked, hotAdapterExact,
       hotTargetIdentityExact, hotAuthorityExact, hotOldDispatches,
       hotOldDispatchesAtRetire, hotNewDispatches, hotOldIdsLive,
       splitAdmissionOpen, roleInflight, roleLive,
       roleInstance,
       restoreValidated, invalidRestoreRejected >>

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
       checkpointImage, checkpointReaderImage, checkpointConcrete,
       checkpointFrontier, checkpointEpoch, checkpointReaderDigest,
       checkpointWriterDigest, restoreGeneration, checkpointConsumed,
       restoreConcrete, restoredReaderDigest, restoredWriterDigest,
       adapterId, adapterDigest, adapterSigned, adapterSourceSchema,
       adapterTargetSchema, restoreMapsMutated, transitionRejects,
       conversionStage, conversionGrantState, conversionFailures,
       conversionBurnedPairs, conversionSourceConcrete,
       conversionReaderConcrete, conversionWriterConcrete, conversionEpoch,
       conversionAlphaVerified, hotPublishStage, hotRollbackSeen,
       hotFailedIdsLive, hotStageFrontier, hotPublishFrontier,
       hotSourceEpoch, hotSourceRechecked, hotAdapterExact,
       hotTargetIdentityExact, hotAuthorityExact, hotOldDispatches,
       hotOldDispatchesAtRetire, hotNewDispatches, hotOldIdsLive,
       splitAdmissionOpen, roleInflight, roleLive, roleInstance,
       restoreValidated,
       invalidRestoreRejected, lastRead, readCount >>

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
    /\ checkpointConcrete = EmptyConcrete
    /\ checkpointFrontier = 0
    /\ checkpointEpoch = 0
    /\ checkpointReaderDigest = "none"
    /\ checkpointWriterDigest = "none"
    /\ restoreGeneration = 0
    /\ checkpointConsumed = FALSE
    /\ restoreConcrete = EmptyConcrete
    /\ restoredReaderDigest = "none"
    /\ restoredWriterDigest = "none"
    /\ adapterId = "none"
    /\ adapterDigest = "none"
    /\ adapterSigned = FALSE
    /\ adapterSourceSchema = "none"
    /\ adapterTargetSchema = "none"
    /\ restoreMapsMutated = {}
    /\ transitionRejects = {}
    /\ conversionStage = "idle"
    /\ conversionGrantState = "fresh"
    /\ conversionFailures = {}
    /\ conversionBurnedPairs = 0
    /\ conversionSourceConcrete = EmptyConcrete
    /\ conversionReaderConcrete = EmptyConcrete
    /\ conversionWriterConcrete = EmptyConcrete
    /\ conversionEpoch = 0
    /\ conversionAlphaVerified = FALSE
    /\ hotPublishStage = "idle"
    /\ hotRollbackSeen = FALSE
    /\ hotFailedIdsLive = FALSE
    /\ hotStageFrontier = 0
    /\ hotPublishFrontier = 0
    /\ hotSourceEpoch = 0
    /\ hotSourceRechecked = FALSE
    /\ hotAdapterExact = FALSE
    /\ hotTargetIdentityExact = FALSE
    /\ hotAuthorityExact = FALSE
    /\ hotOldDispatches = {}
    /\ hotOldDispatchesAtRetire = {}
    /\ hotNewDispatches = {}
    /\ hotOldIdsLive = FALSE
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
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema,
           restoreMapsMutated, transitionRejects, splitAdmissionOpen,
           roleInflight, restoreValidated, invalidRestoreRejected >>
    /\ UNCHANGED conversionVars
    /\ UNCHANGED hotVars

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
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema,
           restoreMapsMutated, transitionRejects, roleInflight, roleLive,
           roleInstance, restoreValidated, invalidRestoreRejected >>
    /\ UNCHANGED conversionVars
    /\ UNCHANGED hotVars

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
    /\ hotOldDispatches' =
        IF hotPublishStage = "committed"
          THEN hotOldDispatches ELSE hotOldDispatches \cup {c}
    /\ hotNewDispatches' =
        IF hotPublishStage = "committed"
          THEN hotNewDispatches \cup {c} ELSE hotNewDispatches
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema,
           restoreMapsMutated, transitionRejects, splitAdmissionOpen,
           roleLive, roleInstance, restoreValidated, invalidRestoreRejected,
           hotPublishStage, hotRollbackSeen, hotFailedIdsLive,
           hotStageFrontier, hotPublishFrontier, hotSourceEpoch,
           hotSourceRechecked, hotAdapterExact, hotTargetIdentityExact,
           hotAuthorityExact, hotOldDispatchesAtRetire, hotOldIdsLive >>
    /\ UNCHANGED conversionVars

CompleteRole(c) ==
    /\ c \in roleInflight
    /\ roleInflight' = roleInflight \ {c}
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema,
           restoreMapsMutated, transitionRejects, splitAdmissionOpen,
           roleLive, roleInstance, restoreValidated, invalidRestoreRejected >>
    /\ UNCHANGED conversionVars
    /\ UNCHANGED hotVars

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
    /\ hotPublishStage = "idle"
    /\ ~hotRollbackSeen
    /\ ~hotOldIdsLive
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
    /\ checkpointConcrete' = EncodeV1(writerImage)
    /\ checkpointFrontier' = writerFrontier
    /\ checkpointEpoch' = graphEpoch
    /\ checkpointReaderDigest' = "reader_v1"
    /\ checkpointWriterDigest' = "writer_v1"
    /\ checkpointConsumed' = FALSE
    /\ restoreConcrete' = EmptyConcrete
    /\ restoredReaderDigest' = "none"
    /\ restoredWriterDigest' = "none"
    /\ adapterId' = "none"
    /\ adapterDigest' = "none"
    /\ adapterSigned' = FALSE
    /\ adapterSourceSchema' = "none"
    /\ adapterTargetSchema' = "none"
    /\ restoreMapsMutated' = {}
    /\ transitionRejects' = {}
    /\ conversionStage' = "idle"
    /\ conversionGrantState' = "fresh"
    /\ conversionFailures' = {}
    /\ conversionBurnedPairs' = 0
    /\ conversionSourceConcrete' = EmptyConcrete
    /\ conversionReaderConcrete' = EmptyConcrete
    /\ conversionWriterConcrete' = EmptyConcrete
    /\ conversionEpoch' = 0
    /\ conversionAlphaVerified' = FALSE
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
    /\ UNCHANGED hotVars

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
    /\ transitionRejects' = transitionRejects \cup {"record"}
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema,
           restoreMapsMutated, splitAdmissionOpen, roleInflight, roleLive,
           roleInstance, restoreValidated >>
    /\ UNCHANGED conversionVars
    /\ UNCHANGED hotVars

(***************************************************************************
 * Invalid transition packages are rejected while both fresh target maps   *
 * are still pristine.  These actions make all four correspondence checks   *
 * independently reachable without changing the abstract object or route.   *
 *************************************************************************)
RejectTransitionInput(reason) ==
    /\ reason \in {"adapter_digest", "adapter_signature", "target_schema",
                    "authority"}
    /\ phase = "checkpointed"
    /\ checkpointed
    /\ ~checkpointConsumed
    /\ reason \notin transitionRejects
    /\ restoreMapsMutated = {}
    /\ transitionRejects' = transitionRejects \cup {reason}
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema,
           restoreMapsMutated, splitAdmissionOpen, roleInflight, roleLive,
           roleInstance, restoreValidated, invalidRestoreRejected >>
    /\ UNCHANGED conversionVars
    /\ UNCHANGED hotVars

RestoreTargetConcrete ==
    IF Mutation = "wrong_target_schema"
      THEN [schema |-> "wrong_schema", payload |-> checkpointImage]
      ELSE MuV1ToV2(checkpointConcrete)

RestoreAdapterDigest ==
    IF Mutation = "wrong_adapter_digest"
      THEN "wrong_adapter" ELSE "adapter_v1_to_v2"

RestoreAdapterSigned == Mutation # "unsigned_adapter"

(***************************************************************************
 * Private adapter execution is a graph stutter.  Each failpoint represents *
 * a real partial target import followed by destruction of that target pair; *
 * the abstract post-state keeps only the burned-pair witness.  Fresh target *
 * instances are then available for a later attempt.                         *
 *************************************************************************)
RollbackPartialConversion(role) ==
    /\ role \in RoleNames
    /\ phase = "checkpointed"
    /\ checkpointed
    /\ ~checkpointConsumed
    /\ Len(checkpointImage) > 0
    /\ conversionStage = "idle"
    /\ conversionGrantState = "fresh"
    /\ role \notin conversionFailures
    /\ restoreMapsMutated = {}
    /\ conversionFailures' = conversionFailures \cup {role}
    /\ conversionBurnedPairs' = conversionBurnedPairs + 1
    /\ conversionSourceConcrete' = checkpointConcrete
    /\ conversionEpoch' = graphEpoch
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema, restoreMapsMutated, transitionRejects,
           conversionStage, conversionGrantState, conversionReaderConcrete,
           conversionWriterConcrete, conversionAlphaVerified,
           splitAdmissionOpen, roleInflight, roleLive, roleInstance,
           restoreValidated, invalidRestoreRejected >>
    /\ UNCHANGED hotVars

ExecutePrivateConversion ==
    /\ phase = "checkpointed"
    /\ checkpointed
    /\ ~checkpointConsumed
    /\ conversionStage = "idle"
    /\ conversionGrantState = "fresh"
    /\ restoreMapsMutated = {}
    /\ \/ RestoreAdapterDigest = "adapter_v1_to_v2"
       \/ Mutation = "wrong_adapter_digest"
    /\ \/ RestoreAdapterSigned
       \/ Mutation = "unsigned_adapter"
    /\ conversionStage' = "verified"
    /\ conversionGrantState' = "staged"
    /\ conversionSourceConcrete' = checkpointConcrete
    /\ conversionReaderConcrete' = RestoreTargetConcrete
    /\ conversionWriterConcrete' = RestoreTargetConcrete
    /\ conversionEpoch' = graphEpoch
    /\ conversionAlphaVerified' =
        (AlphaV1(checkpointConcrete) = AlphaV2(RestoreTargetConcrete))
    /\ restoreMapsMutated' = RoleNames
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema, transitionRejects, conversionFailures,
           conversionBurnedPairs, splitAdmissionOpen, roleInflight, roleLive,
           roleInstance, restoreValidated, invalidRestoreRejected >>
    /\ UNCHANGED hotVars

(***************************************************************************
 * Hot rotation starts from an already published split-v1 graph.  Private  *
 * conversion stages a fresh split-v2 pair without changing that graph.     *
 * Application calls may advance the source after this action; the commit   *
 * transaction must therefore close admission, drain acquired calls, and    *
 * refresh both target images from the final source frontier.                *
 *************************************************************************)
StageHotConversion ==
    /\ phase = "published"
    /\ pairPublished
    /\ restoreGeneration = 0
    /\ oldRetired
    /\ splitAdmissionOpen
    /\ roleLive = RoleNames
    /\ roleInstance = [r \in RoleNames |-> 1]
    /\ readerFrontier = writerFrontier
    /\ readerImage = writerImage
    /\ hotPublishStage = "idle"
    /\ ~hotFailedIdsLive
    /\ conversionStage = "idle"
    /\ conversionGrantState = "fresh"
    /\ graphEpoch + 1 <= MaxEpoch
    /\ adapterId' = "split_v1_to_v2"
    /\ adapterDigest' = "adapter_v1_to_v2"
    /\ adapterSigned' = TRUE
    /\ adapterSourceSchema' = "split_v1"
    /\ adapterTargetSchema' = "split_v2"
    /\ conversionStage' = "verified"
    /\ conversionGrantState' = "staged"
    /\ conversionSourceConcrete' = EncodeV1(writerImage)
    /\ conversionReaderConcrete' = MuV1ToV2(EncodeV1(writerImage))
    /\ conversionWriterConcrete' = MuV1ToV2(EncodeV1(writerImage))
    /\ conversionEpoch' = graphEpoch
    /\ conversionAlphaVerified' = TRUE
    /\ restoreMapsMutated' = RoleNames
    /\ hotStageFrontier' = Len(appHistory)
    /\ hotPublishFrontier' = 0
    /\ hotSourceEpoch' = graphEpoch
    /\ hotSourceRechecked' = FALSE
    /\ hotAdapterExact' = FALSE
    /\ hotTargetIdentityExact' = FALSE
    /\ hotAuthorityExact' = FALSE
    /\ hotOldIdsLive' = TRUE
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest,
           restoredWriterDigest, transitionRejects, conversionFailures,
           conversionBurnedPairs, splitAdmissionOpen, roleInflight, roleLive,
           roleInstance, restoreValidated, invalidRestoreRejected,
           hotPublishStage, hotRollbackSeen, hotFailedIdsLive,
           hotOldDispatches, hotOldDispatchesAtRetire, hotNewDispatches >>

BeginHotPublication ==
    /\ phase = "published"
    /\ pairPublished
    /\ conversionStage = "verified"
    /\ conversionGrantState = "staged"
    /\ hotPublishStage = "idle"
    /\ splitAdmissionOpen
    /\ roleLive = RoleNames
    /\ graphEpoch = conversionEpoch
    /\ hotPublishStage' = "draining"
    /\ hotSourceEpoch' = graphEpoch
    /\ splitAdmissionOpen' = (Mutation = "hot_reopen_before_commit")
    /\ UNCHANGED legacyVars
    /\ UNCHANGED conversionVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema, restoreMapsMutated, transitionRejects,
           roleInflight, roleLive, roleInstance, restoreValidated,
           invalidRestoreRejected, hotRollbackSeen, hotFailedIdsLive,
           hotStageFrontier, hotPublishFrontier, hotSourceRechecked,
           hotAdapterExact, hotTargetIdentityExact, hotAuthorityExact,
           hotOldDispatches, hotOldDispatchesAtRetire, hotNewDispatches,
           hotOldIdsLive >>

RefreshHotPublication ==
    /\ phase = "published"
    /\ pairPublished
    /\ hotPublishStage = "draining"
    /\ conversionStage = "verified"
    /\ conversionGrantState = "staged"
    /\ ~splitAdmissionOpen
    /\ IF Mutation = "hot_retire_before_drain"
          THEN TRUE ELSE roleInflight = {}
    /\ graphEpoch = hotSourceEpoch
    /\ readerFrontier = writerFrontier
    /\ readerImage = writerImage
    /\ conversionSourceConcrete' = EncodeV1(writerImage)
    /\ conversionReaderConcrete' = MuV1ToV2(EncodeV1(writerImage))
    /\ conversionWriterConcrete' = MuV1ToV2(EncodeV1(writerImage))
    /\ conversionEpoch' = graphEpoch
    /\ conversionAlphaVerified' = TRUE
    /\ hotPublishFrontier' = Len(appHistory)
    /\ hotSourceRechecked' = TRUE
    /\ hotAdapterExact' = TRUE
    /\ hotTargetIdentityExact' = TRUE
    /\ hotAuthorityExact' = TRUE
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema, restoreMapsMutated, transitionRejects,
           conversionStage, conversionGrantState, conversionFailures,
           conversionBurnedPairs, splitAdmissionOpen, roleInflight, roleLive,
           roleInstance, restoreValidated, invalidRestoreRejected,
           hotPublishStage, hotRollbackSeen, hotFailedIdsLive,
           hotStageFrontier, hotSourceEpoch, hotOldDispatches,
           hotOldDispatchesAtRetire, hotNewDispatches, hotOldIdsLive >>

(***************************************************************************
 * This is the reversible pre-publication failure cell.  It burns the staged *
 * pair and reopens the unchanged graph.  Candidate IDs remain live until a  *
 * separate user-close action retires them.                                  *
 *************************************************************************)
RollbackHotPublication ==
    /\ hotPublishStage = "draining"
    /\ hotSourceRechecked
    /\ hotAdapterExact
    /\ hotTargetIdentityExact
    /\ hotAuthorityExact
    /\ roleInflight = {}
    /\ ~splitAdmissionOpen
    /\ conversionGrantState = "staged"
    /\ hotPublishStage' = "idle"
    /\ hotRollbackSeen' = TRUE
    /\ hotFailedIdsLive' = TRUE
    /\ splitAdmissionOpen' = TRUE
    /\ conversionStage' = "idle"
    /\ conversionGrantState' = "fresh"
    /\ conversionSourceConcrete' = EmptyConcrete
    /\ conversionReaderConcrete' = EmptyConcrete
    /\ conversionWriterConcrete' = EmptyConcrete
    /\ conversionEpoch' = 0
    /\ conversionAlphaVerified' = FALSE
    /\ restoreMapsMutated' = {}
    /\ hotPublishFrontier' = 0
    /\ hotSourceEpoch' = 0
    /\ hotSourceRechecked' = FALSE
    /\ hotAdapterExact' = FALSE
    /\ hotTargetIdentityExact' = FALSE
    /\ hotAuthorityExact' = FALSE
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema, transitionRejects, conversionFailures,
           conversionBurnedPairs, roleInflight, roleLive, roleInstance,
           restoreValidated, invalidRestoreRejected, hotStageFrontier,
           hotOldDispatches, hotOldDispatchesAtRetire, hotNewDispatches,
           hotOldIdsLive >>

RetireHotFailedIds ==
    /\ hotRollbackSeen
    /\ hotFailedIdsLive
    /\ hotPublishStage = "idle"
    /\ conversionStage = "idle"
    /\ conversionGrantState = "fresh"
    /\ hotFailedIdsLive' = FALSE
    /\ UNCHANGED legacyVars
    /\ UNCHANGED conversionVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema, restoreMapsMutated, transitionRejects,
           splitAdmissionOpen, roleInflight, roleLive, roleInstance,
           restoreValidated, invalidRestoreRejected, hotPublishStage,
           hotRollbackSeen, hotStageFrontier, hotPublishFrontier,
           hotSourceEpoch, hotSourceRechecked, hotAdapterExact,
           hotTargetIdentityExact, hotAuthorityExact, hotOldDispatches,
           hotOldDispatchesAtRetire, hotNewDispatches, hotOldIdsLive >>

(***************************************************************************
 * Unique hot-publication linearization point.  Both role instances, their   *
 * common epoch, the graph frontier, and both grants change in this one       *
 * transition.  There is no reply-copy action after it.                       *
 *************************************************************************)
CommitHotPublication ==
    /\ phase = "published"
    /\ pairPublished
    /\ hotPublishStage = "draining"
    /\ conversionStage = "verified"
    /\ conversionGrantState = "staged"
    /\ graphEpoch = hotSourceEpoch
    /\ graphEpoch + 1 <= MaxEpoch
    /\ roleLive = RoleNames
    /\ IF Mutation = "hot_retire_before_drain"
          THEN roleInflight # {} ELSE roleInflight = {}
    /\ IF Mutation = "hot_reopen_before_commit"
          THEN splitAdmissionOpen ELSE ~splitAdmissionOpen
    /\ IF Mutation = "hot_publish_without_recheck"
          THEN TRUE
          ELSE /\ hotSourceRechecked
               /\ hotAdapterExact
               /\ hotTargetIdentityExact
               /\ hotAuthorityExact
               /\ hotPublishFrontier = Len(appHistory)
               /\ conversionSourceConcrete = EncodeV1(writerImage)
               /\ conversionReaderConcrete = MuV1ToV2(conversionSourceConcrete)
               /\ conversionWriterConcrete = conversionReaderConcrete
               /\ AlphaV1(conversionSourceConcrete) =
                    AlphaV2(conversionReaderConcrete)
    /\ graphEpoch' = graphEpoch + 1
    /\ readEpoch' = graphEpoch + 1
    /\ writeEpoch' = graphEpoch + 1
    /\ roleInstance' =
        IF Mutation = "hot_partial_publish"
          THEN [roleInstance EXCEPT !["reader"] = @ + 1]
          ELSE [r \in RoleNames |-> roleInstance[r] + 1]
    /\ readerRights' =
        IF Mutation = "hot_authority_amplification"
          THEN {"read", "admin"} ELSE readerRights
    /\ conversionStage' = "published"
    /\ conversionGrantState' = "consumed"
    /\ splitBase' = appHistory
    /\ splitDelta' = <<>>
    /\ splitReplay' = 0
    /\ postDelta' = <<>>
    /\ publishFrontier' = Len(appHistory)
    /\ writerFrontier' = Len(appHistory)
    /\ readerFrontier' = Len(appHistory)
    /\ readerImage' = appHistory
    /\ writerImage' = appHistory
    /\ readGateOpen' = TRUE
    /\ splitAdmissionOpen' = TRUE
    /\ hotPublishStage' = "committed"
    /\ hotPublishFrontier' = Len(appHistory)
    /\ hotOldDispatchesAtRetire' =
        IF roleInflight = {} THEN hotOldDispatches ELSE {}
    /\ hotOldIdsLive' = TRUE
    /\ UNCHANGED
        << phase, readRoute, writeRoute, pairPublished, pairSigned,
           predecessorValid, readerObject, writerObject, readerRole,
           writerRole, writerRights, combinedImage, appHistory, writeState,
           oldAdmissionOpen, oldInflight, oldRetired, oldUseCount,
           oldUseAtRetire, readerFaultSeen, writerReplayCount, lastRead,
           readCount >>
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema, restoreMapsMutated, transitionRejects,
           conversionFailures, conversionBurnedPairs,
           conversionSourceConcrete, conversionReaderConcrete,
           conversionWriterConcrete, conversionEpoch,
           conversionAlphaVerified, roleInflight, roleLive,
           restoreValidated, invalidRestoreRejected, hotRollbackSeen,
           hotFailedIdsLive, hotStageFrontier, hotSourceEpoch,
           hotSourceRechecked, hotAdapterExact, hotTargetIdentityExact,
           hotAuthorityExact, hotOldDispatches, hotNewDispatches >>

CloseHotRetiredRoleFds ==
    /\ hotPublishStage = "committed"
    /\ hotOldIdsLive
    /\ roleInflight = {}
    /\ hotOldIdsLive' = FALSE
    /\ UNCHANGED legacyVars
    /\ UNCHANGED conversionVars
    /\ UNCHANGED
        << checkpointed, checkpointId, checkpointImage,
           checkpointReaderImage, checkpointConcrete, checkpointFrontier,
           checkpointEpoch, checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema, restoreMapsMutated, transitionRejects,
           splitAdmissionOpen, roleInflight, roleLive, roleInstance,
           restoreValidated, invalidRestoreRejected, hotPublishStage,
           hotRollbackSeen, hotFailedIdsLive, hotStageFrontier,
           hotPublishFrontier, hotSourceEpoch, hotSourceRechecked,
           hotAdapterExact, hotTargetIdentityExact, hotAuthorityExact,
           hotOldDispatches, hotOldDispatchesAtRetire, hotNewDispatches >>

RestorePairImage(restoredImage, validated, liveRoles, instances,
                 predecessorStillRetired, concreteImage, readerDigest,
                 writerDigest, selectedAdapterId, selectedAdapterDigest,
                 selectedAdapterSigned, sourceSchema, targetSchema,
                 restoredReaderRights, restoredWriterRights) ==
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
    /\ readerRights' = restoredReaderRights
    /\ writerRights' = restoredWriterRights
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
    /\ restoreConcrete' = concreteImage
    /\ restoredReaderDigest' = readerDigest
    /\ restoredWriterDigest' = writerDigest
    /\ adapterId' = selectedAdapterId
    /\ adapterDigest' = selectedAdapterDigest
    /\ adapterSigned' = selectedAdapterSigned
    /\ adapterSourceSchema' = sourceSchema
    /\ adapterTargetSchema' = targetSchema
    /\ restoreMapsMutated' = RoleNames
    /\ conversionStage' = "published"
    /\ conversionGrantState' = "consumed"
    /\ splitAdmissionOpen' = TRUE
    /\ roleInflight' = {}
    /\ roleLive' = liveRoles
    /\ roleInstance' = instances
    /\ restoreValidated' = validated
    /\ invalidRestoreRejected' = FALSE
    /\ UNCHANGED
        << pairSigned, predecessorValid, readerObject, writerObject,
           readerRole, writerRole, combinedImage,
           appHistory, writeState, oldAdmissionOpen, oldInflight,
           oldUseCount, oldUseAtRetire, readerFaultSeen, writerReplayCount,
           checkpointId, checkpointImage, checkpointReaderImage,
           checkpointConcrete, checkpointFrontier, checkpointEpoch,
           checkpointReaderDigest, checkpointWriterDigest, transitionRejects,
           conversionFailures, conversionBurnedPairs,
           conversionSourceConcrete, conversionReaderConcrete,
           conversionWriterConcrete, conversionEpoch,
           conversionAlphaVerified,
           lastRead, readCount >>
    /\ UNCHANGED hotVars

RestoreReaderRights ==
    IF Mutation = "restore_authority_amplification"
      THEN {"read", "admin"} ELSE {"read"}

RestoreTransition ==
    /\ \/ /\ conversionStage = "verified"
           /\ conversionGrantState = "staged"
           /\ \/ conversionAlphaVerified
              \/ Mutation = "wrong_target_schema"
       \/ Mutation = "publish_unvalidated_restore"
    /\ \/ RestoreAdapterDigest = "adapter_v1_to_v2"
       \/ Mutation = "wrong_adapter_digest"
    /\ \/ RestoreAdapterSigned
       \/ Mutation = "unsigned_adapter"
    /\ \/ /\ RestoreTargetConcrete = MuV1ToV2(checkpointConcrete)
           /\ AlphaV1(checkpointConcrete) = AlphaV2(RestoreTargetConcrete)
       \/ Mutation = "wrong_target_schema"
    /\ \/ RestoreReaderRights \cup {"append"} \subseteq {"read", "append"}
       \/ Mutation = "restore_authority_amplification"
    /\ RestorePairImage(
        AlphaV2(RestoreTargetConcrete),
        Mutation # "publish_unvalidated_restore",
        IF Mutation = "restore_one_role" THEN {"reader"} ELSE RoleNames,
        IF Mutation = "reuse_role_instances"
          THEN roleInstance ELSE [r \in RoleNames |-> 2],
        Mutation # "resurrect_predecessor",
        RestoreTargetConcrete, "reader_v2", "writer_v2",
        "split_v1_to_v2", RestoreAdapterDigest, RestoreAdapterSigned,
        checkpointConcrete.schema, RestoreTargetConcrete.schema,
        RestoreReaderRights, {"append"})

AcceptCorruptRestoreMutant ==
    /\ Mutation = "accept_corrupt_restore"
    /\ Len(checkpointImage) > 0
    /\ RestorePairImage(
        Prefix(checkpointImage, Len(checkpointImage) - 1),
        FALSE, RoleNames, [r \in RoleNames |-> 2], TRUE,
        [schema |-> "split_v2",
         payload |-> Prefix(checkpointImage, Len(checkpointImage) - 1)],
        "reader_v2", "writer_v2", "split_v1_to_v2",
        "adapter_v1_to_v2", TRUE, "split_v1", "split_v2", {"read"},
        {"append"})

ReuseCheckpointMutant ==
    /\ Mutation = "reuse_checkpoint"
    /\ checkpointConsumed
    /\ phase = "published"
    /\ checkpointed' = TRUE
    /\ UNCHANGED legacyVars
    /\ UNCHANGED
        << checkpointId, checkpointImage, checkpointReaderImage,
           checkpointConcrete, checkpointFrontier, checkpointEpoch,
           checkpointReaderDigest, checkpointWriterDigest,
           restoreGeneration, checkpointConsumed, restoreConcrete,
           restoredReaderDigest, restoredWriterDigest, adapterId,
           adapterDigest, adapterSigned, adapterSourceSchema,
           adapterTargetSchema,
           restoreMapsMutated, transitionRejects, splitAdmissionOpen,
           roleInflight, roleLive, roleInstance, restoreValidated,
           invalidRestoreRejected >>
    /\ UNCHANGED conversionVars
    /\ UNCHANGED hotVars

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
    \/ \E reason \in {"adapter_digest", "adapter_signature",
                       "target_schema", "authority"} :
          RejectTransitionInput(reason)
    \/ \E role \in RoleNames : RollbackPartialConversion(role)
    \/ ExecutePrivateConversion
    \/ StageHotConversion
    \/ BeginHotPublication
    \/ RefreshHotPublication
    \/ RollbackHotPublication
    \/ RetireHotFailedIds
    \/ CommitHotPublication
    \/ CloseHotRetiredRoleFds
    \/ RestoreTransition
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
    /\ checkpointConcrete \in [schema : Schemas, payload : Seq(Writes)]
    /\ checkpointFrontier \in 0..Cardinality(Writes)
    /\ checkpointEpoch \in 0..MaxEpoch
    /\ checkpointReaderDigest \in ComponentDigests
    /\ checkpointWriterDigest \in ComponentDigests
    /\ restoreGeneration \in 0..1
    /\ checkpointConsumed \in BOOLEAN
    /\ restoreConcrete \in [schema : Schemas, payload : Seq(Writes)]
    /\ restoredReaderDigest \in ComponentDigests
    /\ restoredWriterDigest \in ComponentDigests
    /\ adapterId \in AdapterIds
    /\ adapterDigest \in AdapterDigests
    /\ adapterSigned \in BOOLEAN
    /\ adapterSourceSchema \in Schemas
    /\ adapterTargetSchema \in Schemas
    /\ restoreMapsMutated \subseteq RoleNames
    /\ transitionRejects \subseteq TransitionRejectReasons
    /\ conversionStage \in ConversionStages
    /\ conversionGrantState \in ConversionGrantStates
    /\ conversionFailures \subseteq RoleNames
    /\ conversionBurnedPairs \in 0..Cardinality(RoleNames)
    /\ conversionSourceConcrete \in [schema : Schemas, payload : Seq(Writes)]
    /\ conversionReaderConcrete \in [schema : Schemas, payload : Seq(Writes)]
    /\ conversionWriterConcrete \in [schema : Schemas, payload : Seq(Writes)]
    /\ conversionEpoch \in 0..MaxEpoch
    /\ conversionAlphaVerified \in BOOLEAN
    /\ splitAdmissionOpen \in BOOLEAN
    /\ roleInflight \subseteq OldCalls
    /\ roleLive \subseteq RoleNames
    /\ roleInstance \in [RoleNames -> 0..3]
    /\ hotPublishStage \in HotPublishStages
    /\ hotRollbackSeen \in BOOLEAN
    /\ hotFailedIdsLive \in BOOLEAN
    /\ hotStageFrontier \in 0..Cardinality(Writes)
    /\ hotPublishFrontier \in 0..Cardinality(Writes)
    /\ hotSourceEpoch \in 0..MaxEpoch
    /\ hotSourceRechecked \in BOOLEAN
    /\ hotAdapterExact \in BOOLEAN
    /\ hotTargetIdentityExact \in BOOLEAN
    /\ hotAuthorityExact \in BOOLEAN
    /\ hotOldDispatches \subseteq OldCalls
    /\ hotOldDispatchesAtRetire \subseteq OldCalls
    /\ hotNewDispatches \subseteq OldCalls
    /\ hotOldIdsLive \in BOOLEAN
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
          /\ graphEpoch = restoreGeneration + 2 +
                (IF hotPublishStage = "committed" THEN 1 ELSE 0)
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
          /\ checkpointConcrete = EncodeV1(checkpointImage)
          /\ checkpointEpoch = 2
    /\ invalidRestoreRejected =>
          /\ checkpointed
          /\ ~pairPublished
          /\ roleLive = {}
          /\ checkpointImage = appHistory
    /\ restoreGeneration = 1 => restoreValidated

(***************************************************************************
 * A schema transition binds one signed adapter and two new component       *
 * digests to the checkpoint's concrete v1 encoding.  Mu changes that       *
 * encoding to v2 while the two abstraction functions expose the identical  *
 * stable object state.  The transition is a concrete graph rewrite but an   *
 * AbstractTraceSpec stutter; publication remains its only visible step.     *
 *************************************************************************)
CheckpointEncodingExact ==
    checkpointId # "none" =>
      /\ checkpointConcrete = EncodeV1(checkpointImage)
      /\ checkpointReaderDigest = "reader_v1"
      /\ checkpointWriterDigest = "writer_v1"

AdapterBindingExact ==
    restoreGeneration = 1 =>
      /\ adapterId = "split_v1_to_v2"
      /\ adapterDigest = "adapter_v1_to_v2"
      /\ adapterSigned
      /\ adapterSourceSchema = checkpointConcrete.schema
      /\ adapterSourceSchema = "split_v1"
      /\ adapterTargetSchema = restoreConcrete.schema
      /\ adapterTargetSchema = "split_v2"
      /\ restoredReaderDigest = "reader_v2"
      /\ restoredWriterDigest = "writer_v2"
      /\ restoredReaderDigest # checkpointReaderDigest
      /\ restoredWriterDigest # checkpointWriterDigest

RestoreAdapterRefines ==
    restoreGeneration = 1 =>
      /\ restoreConcrete = MuV1ToV2(checkpointConcrete)
      /\ AlphaV1(checkpointConcrete) = AlphaV2(restoreConcrete)
      /\ splitBase = AlphaV2(restoreConcrete)

RestoreAuthorityConserved ==
    restoreGeneration = 1 =>
      /\ readerRights = {"read"}
      /\ writerRights = {"append"}
      /\ (readerRights \cup writerRights) \subseteq {"read", "append"}

PrivateConversionRollbackExact ==
    /\ conversionBurnedPairs = Cardinality(conversionFailures)
    /\ conversionStage = "idle" =>
          /\ conversionGrantState = "fresh"
          /\ conversionReaderConcrete = EmptyConcrete
          /\ conversionWriterConcrete = EmptyConcrete
          /\ ~conversionAlphaVerified
          /\ restoreMapsMutated = {}

PrivateConversionBeforePublication ==
    /\ conversionStage = "verified" =>
          /\ conversionGrantState = "staged"
          /\ graphEpoch = conversionEpoch
          /\ \/ /\ checkpointed
                 /\ ~pairPublished
                 /\ ~checkpointConsumed
                 /\ restoreGeneration = 0
                 /\ conversionEpoch = checkpointEpoch
             \/ /\ phase \in {"published", "recovering"}
                 /\ pairPublished
                 /\ hotPublishStage \in {"idle", "draining"}
    /\ conversionStage = "published" =>
          /\ pairPublished
          /\ conversionGrantState = "consumed"
          /\ graphEpoch = conversionEpoch + 1
          /\ \/ checkpointConsumed
             \/ hotPublishStage = "committed"

PrivateConversionRefines ==
    conversionStage \in {"verified", "published"} =>
      /\ conversionReaderConcrete = MuV1ToV2(conversionSourceConcrete)
      /\ conversionWriterConcrete = conversionReaderConcrete
      /\ AlphaV1(conversionSourceConcrete) =
          AlphaV2(conversionReaderConcrete)
      /\ conversionAlphaVerified
      /\ restoreMapsMutated = RoleNames

(***************************************************************************
 * Hot publication obligations.  Draining is a closed, reversible state.   *
 * The commit action is the only state that advances the graph epoch and     *
 * consumes grants; it installs both fresh role instances together.          *
 *************************************************************************)
HotGateClosedBeforeCommit ==
    hotPublishStage = "draining" => ~splitAdmissionOpen

HotRollbackExact ==
    hotRollbackSeen /\ hotPublishStage = "idle" /\
    conversionStage = "idle" =>
      /\ pairPublished
      /\ graphEpoch = 2
      /\ readEpoch = 2
      /\ writeEpoch = 2
      /\ roleInstance = [r \in RoleNames |-> 1]
      /\ splitAdmissionOpen
      /\ conversionStage = "idle"
      /\ conversionGrantState = "fresh"
      /\ restoreMapsMutated = {}

HotAtomicPairPublication ==
    hotPublishStage = "committed" =>
      /\ graphEpoch = 3
      /\ readEpoch = graphEpoch
      /\ writeEpoch = graphEpoch
      /\ roleInstance = [r \in RoleNames |-> 2]
      /\ conversionGrantState = "consumed"
      /\ splitAdmissionOpen

HotPublicationRechecksExact ==
    hotPublishStage = "committed" =>
      /\ hotSourceRechecked
      /\ hotAdapterExact
      /\ hotTargetIdentityExact
      /\ hotAuthorityExact
      /\ hotPublishFrontier <= Len(appHistory)
      /\ graphEpoch = hotSourceEpoch + 1
      /\ conversionSourceConcrete =
           EncodeV1(Prefix(writerImage, hotPublishFrontier))
      /\ conversionReaderConcrete = MuV1ToV2(conversionSourceConcrete)
      /\ conversionWriterConcrete = conversionReaderConcrete
      /\ AlphaV1(conversionSourceConcrete) =
           AlphaV2(conversionReaderConcrete)

HotRetirementAfterDrain ==
    hotPublishStage = "committed" =>
      hotOldDispatchesAtRetire = hotOldDispatches

NoHotRetiredRoleUse ==
    hotPublishStage = "committed" =>
      hotOldDispatches = hotOldDispatchesAtRetire

InvalidTransitionBeforeMapMutation ==
    /\ conversionStage = "idle" => restoreMapsMutated = {}
    /\ conversionStage \in {"verified", "published"} =>
          restoreMapsMutated = RoleNames
    /\ transitionRejects \subseteq TransitionRejectReasons
    /\ checkpointed /\ conversionStage = "idle" =>
          restoreMapsMutated = {}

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

NoPrivateConversionWitness ==
    ~(/\ conversionStage = "verified"
      /\ conversionFailures = RoleNames
      /\ conversionBurnedPairs = 2
      /\ conversionGrantState = "staged"
      /\ checkpointed
      /\ ~pairPublished
      /\ graphEpoch = checkpointEpoch
      /\ graphEpoch = conversionEpoch
      /\ AlphaV1(conversionSourceConcrete) =
          AlphaV2(conversionReaderConcrete)
      /\ conversionReaderConcrete = conversionWriterConcrete
      /\ restoreMapsMutated = RoleNames)

NoHotPublicationWitness ==
    ~(/\ hotPublishStage = "committed"
      /\ hotRollbackSeen
      /\ ~hotFailedIdsLive
      /\ ~hotOldIdsLive
      /\ conversionGrantState = "consumed"
      /\ graphEpoch = 3
      /\ hotPublishFrontier > hotStageFrontier
      /\ hotOldDispatches # {}
      /\ hotNewDispatches # {}
      /\ hotOldDispatchesAtRetire = hotOldDispatches
      /\ conversionReaderConcrete = conversionWriterConcrete
      /\ AlphaV1(conversionSourceConcrete) =
           AlphaV2(conversionReaderConcrete)
      /\ readerImage = writerImage
      /\ readerImage = appHistory
      /\ splitAdmissionOpen)

NoCheckpointRestoreWitness ==
    ~(/\ phase = "published"
      /\ pairPublished
      /\ oldRetired
      /\ checkpointConsumed
      /\ restoreGeneration = 1
      /\ graphEpoch = 3
      /\ adapterId = "split_v1_to_v2"
      /\ adapterDigest = "adapter_v1_to_v2"
      /\ adapterSigned
      /\ adapterSourceSchema = "split_v1"
      /\ adapterTargetSchema = "split_v2"
      /\ restoredReaderDigest = "reader_v2"
      /\ restoredWriterDigest = "writer_v2"
      /\ AlphaV1(checkpointConcrete) = AlphaV2(restoreConcrete)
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

NoTransitionRejectWitness ==
    ~(/\ phase = "checkpointed"
      /\ checkpointed
      /\ {"adapter_digest", "adapter_signature", "target_schema",
           "authority"}
            \subseteq transitionRejects
      /\ restoreMapsMutated = {}
      /\ ~checkpointConsumed
      /\ checkpointImage = appHistory)

=============================================================================
