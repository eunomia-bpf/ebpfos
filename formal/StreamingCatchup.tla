-------------------------- MODULE StreamingCatchup --------------------------
EXTENDS Naturals, Sequences, FiniteSets

(***************************************************************************
 * A finite safety model for one streaming source-to-candidate replacement. *
 *                                                                         *
 * Each writer ID denotes one distinct byte chunk.  sourceEffects is the   *
 * concrete source-side effect history; captured/ring are independent      *
 * migration evidence.  No writable abstract value drives either history. *
 * The controller atomically transfers a bounded ring prefix into a        *
 * persistent inflight batch, immediately reuses those physical slots,     *
 * replays the owned payload, verifies that batch interval, and only then  *
 * releases payload ownership.  A separate frozen full-image scan is the   *
 * publication witness.                                                    *
 *                                                                         *
 * The migration is deliberately one-shot: it ends in published or aborted*
 * and cannot restart.  Writers may be backpressured and woken, but each    *
 * writer can commit at most once.                                         *
 *************************************************************************)

CONSTANTS
    Writers,
    BaseByte,
    RingCapacity,
    BatchSize,
    Mutation

Mutations ==
    {"none", "lost_delta", "duplicate_replay", "drop_batch_payload",
     "unverified_drop_ownership", "full_ring_commit", "stale_waiter",
     "skip_full_validation", "corrupt_released_publish"}

ASSUME Writers # {}
ASSUME IsFiniteSet(Writers)
ASSUME BaseByte \notin Writers
ASSUME RingCapacity >= 1
ASSUME RingCapacity < Cardinality(Writers)
ASSUME BatchSize >= 1
ASSUME BatchSize <= RingCapacity
ASSUME Mutation \in Mutations

WriterStates == {"fresh", "selected", "waiting", "woken", "committed"}
Routes       == {"source", "candidate"}
Phases       == {"copying", "frozen", "published", "aborted"}
BatchPhases  == {"idle", "taken", "replayed", "verified"}
FullValidationStates == {"not_validated", "validated"}
WakeReasons  == {"none", "full", "space", "publish", "abort"}
TerminalPhases == {"published", "aborted"}

MaxWrites == Cardinality(Writers)
FullValidationRecords ==
    [state : FullValidationStates, tail : 0..MaxWrites]
Prefix(s, n) == SubSeq(s, 1, n)
Drop(s, n)   == SubSeq(s, n + 1, Len(s))
Suffix(s, n) == SubSeq(s, Len(s) - n + 1, Len(s))
NoDuplicates(s) ==
    \A i, j \in 1..Len(s) : i # j => s[i] # s[j]

VARIABLES
    phase,
    route,
    epoch,
    generation,
    writerStatus,
    selectedRoute,
    selectedGeneration,
    wakeReason,
    sourceEffects,
    enqueueAcks,
    terminalEffects,
    captured,
    ring,
    dequeued,
    released,
    head,
    tail,
    batch,
    batchPhase,
    replayed,
    replayFrontier,
    candidateBytes,
    verified,
    verifiedBytes,
    verifyFrontier,
    freezeTail,
    fullValidation

vars ==
    << phase, route, epoch, generation, writerStatus, selectedRoute,
       selectedGeneration, wakeReason, sourceEffects, enqueueAcks,
       terminalEffects, captured, ring, dequeued, released, head, tail, batch,
       batchPhase, replayed, replayFrontier, candidateBytes, verified,
       verifiedBytes, verifyFrontier, freezeTail, fullValidation >>

SourceBytes == <<BaseByte>> \o sourceEffects

Init ==
    /\ phase = "copying"
    /\ route = "source"
    /\ epoch = 1
    /\ generation = 1
    /\ writerStatus = [w \in Writers |-> "fresh"]
    /\ selectedRoute = [w \in Writers |-> "source"]
    /\ selectedGeneration = [w \in Writers |-> 0]
    /\ wakeReason = [w \in Writers |-> "none"]
    /\ sourceEffects = <<>>
    /\ enqueueAcks = <<>>
    /\ terminalEffects = <<>>
    /\ captured = <<>>
    /\ ring = <<>>
    /\ dequeued = <<>>
    /\ released = <<>>
    /\ head = 0
    /\ tail = 0
    /\ batch = <<>>
    /\ batchPhase = "idle"
    /\ replayed = <<>>
    /\ replayFrontier = 0
    /\ candidateBytes = <<BaseByte>>
    /\ verified = <<>>
    /\ verifiedBytes = <<BaseByte>>
    /\ verifyFrontier = 0
    /\ freezeTail = 0
    /\ fullValidation = [state |-> "not_validated", tail |-> 0]

SelectFresh(w) ==
    /\ w \in Writers
    /\ writerStatus[w] = "fresh"
    /\ phase \in {"copying", "published", "aborted"}
    /\ writerStatus' = [writerStatus EXCEPT ![w] = "selected"]
    /\ selectedRoute' = [selectedRoute EXCEPT ![w] = route]
    /\ selectedGeneration' =
        [selectedGeneration EXCEPT ![w] = generation]
    /\ wakeReason' = [wakeReason EXCEPT ![w] = "none"]
    /\ UNCHANGED
        << phase, route, epoch, generation, sourceEffects, enqueueAcks,
           terminalEffects, captured, ring, dequeued, released, head, tail,
           batch,
           batchPhase, replayed, replayFrontier, candidateBytes, verified,
           verifiedBytes, verifyFrontier, freezeTail, fullValidation >>

ReselectWoken(w) ==
    /\ w \in Writers
    /\ writerStatus[w] = "woken"
    /\ phase \in {"copying", "published", "aborted"}
    /\ writerStatus' = [writerStatus EXCEPT ![w] = "selected"]
    /\ selectedRoute' = [selectedRoute EXCEPT ![w] = route]
    /\ selectedGeneration' =
        [selectedGeneration EXCEPT ![w] = generation]
    /\ wakeReason' = [wakeReason EXCEPT ![w] = "none"]
    /\ UNCHANGED
        << phase, route, epoch, generation, sourceEffects, enqueueAcks,
           terminalEffects, captured, ring, dequeued, released, head, tail,
           batch,
           batchPhase, replayed, replayFrontier, candidateBytes, verified,
           verifiedBytes, verifyFrontier, freezeTail, fullValidation >>

(***************************************************************************
 * A source effect becomes visible only in the same atomic action that     *
 * acknowledges a free ring slot and appends the delta.  lost_delta drops *
 * that already-acknowledged delta after applying the source effect.       *
 *************************************************************************)
CommitSource(w) ==
    /\ w \in Writers
    /\ phase = "copying"
    /\ route = "source"
    /\ writerStatus[w] = "selected"
    /\ selectedRoute[w] = route
    /\ selectedGeneration[w] = generation
    /\ Len(ring) < RingCapacity
    /\ writerStatus' = [writerStatus EXCEPT ![w] = "committed"]
    /\ sourceEffects' = Append(sourceEffects, w)
    /\ enqueueAcks' = Append(enqueueAcks, w)
    /\ captured' =
        IF Mutation = "lost_delta" THEN captured ELSE Append(captured, w)
    /\ ring' =
        IF Mutation = "lost_delta" THEN ring ELSE Append(ring, w)
    /\ tail' =
        IF Mutation = "lost_delta" THEN tail ELSE tail + 1
    /\ wakeReason' = [wakeReason EXCEPT ![w] = "none"]
    /\ UNCHANGED
        << phase, route, epoch, generation, selectedRoute,
           selectedGeneration, terminalEffects, dequeued, released, head,
           batch,
           batchPhase, replayed, replayFrontier, candidateBytes, verified,
           verifiedBytes, verifyFrontier, freezeTail, fullValidation >>

(***************************************************************************
 * The full-ring mutant applies a source effect without an enqueue ack.    *
 *************************************************************************)
CommitSourceWhileFullMutant(w) ==
    /\ Mutation = "full_ring_commit"
    /\ w \in Writers
    /\ phase = "copying"
    /\ route = "source"
    /\ writerStatus[w] = "selected"
    /\ selectedRoute[w] = route
    /\ selectedGeneration[w] = generation
    /\ Len(ring) = RingCapacity
    /\ writerStatus' = [writerStatus EXCEPT ![w] = "committed"]
    /\ sourceEffects' = Append(sourceEffects, w)
    /\ wakeReason' = [wakeReason EXCEPT ![w] = "none"]
    /\ UNCHANGED
        << phase, route, epoch, generation, selectedRoute,
           selectedGeneration, enqueueAcks, terminalEffects, captured,
           ring, dequeued, released, head, tail, batch, batchPhase, replayed,
           replayFrontier, candidateBytes, verified, verifiedBytes,
           verifyFrontier, freezeTail, fullValidation >>

BlockOnFull(w) ==
    /\ w \in Writers
    /\ phase = "copying"
    /\ route = "source"
    /\ writerStatus[w] = "selected"
    /\ selectedRoute[w] = route
    /\ selectedGeneration[w] = generation
    /\ Len(ring) = RingCapacity
    /\ writerStatus' = [writerStatus EXCEPT ![w] = "waiting"]
    /\ wakeReason' = [wakeReason EXCEPT ![w] = "full"]
    /\ UNCHANGED
        << phase, route, epoch, generation, selectedRoute,
           selectedGeneration, sourceEffects, enqueueAcks,
           terminalEffects, captured, ring, dequeued, released, head, tail,
           batch,
           batchPhase, replayed, replayFrontier, candidateBytes, verified,
           verifiedBytes, verifyFrontier, freezeTail, fullValidation >>

(***************************************************************************
 * The controller owns at most one persistent batch.  Take atomically      *
 * copies the FIFO prefix into that batch, advances the physical ring head,*
 * and wakes blocked producers.  The slots may be reused immediately, but  *
 * the copied payload remains owned by batch until verified and released.  *
 *************************************************************************)
TakeBatch(n) ==
    /\ phase \in {"copying", "frozen"}
    /\ batchPhase = "idle"
    /\ n \in 1..BatchSize
    /\ n <= Len(ring)
    /\ dequeued' = dequeued \o Prefix(ring, n)
    /\ head' = head + n
    /\ ring' = Drop(ring, n)
    /\ batch' =
        IF Mutation = "drop_batch_payload" THEN <<>> ELSE Prefix(ring, n)
    /\ batchPhase' = "taken"
    /\ writerStatus' =
        [w \in Writers |->
            IF phase = "copying" /\ writerStatus[w] = "waiting"
              THEN "woken"
              ELSE writerStatus[w]]
    /\ wakeReason' =
        [w \in Writers |->
            IF phase = "copying" /\ writerStatus[w] = "waiting"
              THEN "space"
              ELSE wakeReason[w]]
    /\ UNCHANGED
        << phase, route, epoch, generation, selectedRoute,
           selectedGeneration, sourceEffects, enqueueAcks,
           terminalEffects, captured, released, tail,
           replayed, replayFrontier, candidateBytes, verified,
           verifiedBytes, verifyFrontier, freezeTail, fullValidation >>

ReplayBatch ==
    /\ phase \in {"copying", "frozen"}
    /\ batchPhase = "taken"
    /\ batch # <<>>
    /\ replayed' =
        IF Mutation = "duplicate_replay"
          THEN replayed \o batch \o batch
          ELSE replayed \o batch
    /\ replayFrontier' =
        IF Mutation = "duplicate_replay"
          THEN replayFrontier + (2 * Len(batch))
          ELSE replayFrontier + Len(batch)
    /\ candidateBytes' =
        IF Mutation = "duplicate_replay"
          THEN candidateBytes \o batch \o batch
          ELSE IF Mutation = "corrupt_released_publish" /\ released # <<>>
            THEN [candidateBytes EXCEPT ![2] = BaseByte] \o batch
            ELSE candidateBytes \o batch
    /\ batchPhase' = "replayed"
    /\ UNCHANGED
        << phase, route, epoch, generation, writerStatus, selectedRoute,
           selectedGeneration, wakeReason, sourceEffects, enqueueAcks,
           terminalEffects, captured, ring, dequeued, released, head, tail,
           batch,
           verified, verifiedBytes, verifyFrontier, freezeTail,
           fullValidation >>

VerifyBatch ==
    /\ phase \in {"copying", "frozen"}
    /\ batchPhase = "replayed"
    /\ Len(candidateBytes) = replayFrontier + 1
    /\ Suffix(candidateBytes, Len(batch)) = batch
    /\ verified' = replayed
    /\ verifiedBytes' = verifiedBytes \o batch
    /\ verifyFrontier' = replayFrontier
    /\ batchPhase' = "verified"
    /\ UNCHANGED
        << phase, route, epoch, generation, writerStatus, selectedRoute,
           selectedGeneration, wakeReason, sourceEffects, enqueueAcks,
           terminalEffects, captured, ring, dequeued, released, head, tail,
           batch,
           replayed, replayFrontier, candidateBytes, freezeTail,
           fullValidation >>

ReleaseBatch ==
    /\ phase \in {"copying", "frozen"}
    /\ \/ batchPhase = "verified"
       \/ /\ Mutation = "unverified_drop_ownership"
          /\ batchPhase = "replayed"
    /\ batch # <<>>
    /\ released' = released \o batch
    /\ batch' = <<>>
    /\ batchPhase' = "idle"
    /\ UNCHANGED
        << phase, route, epoch, generation, writerStatus, selectedRoute,
           selectedGeneration, wakeReason, sourceEffects, enqueueAcks,
           terminalEffects, captured, ring, dequeued, head, tail, replayed,
           replayFrontier, candidateBytes, verified, verifiedBytes,
           verifyFrontier, freezeTail, fullValidation >>

Freeze ==
    /\ phase = "copying"
    /\ phase' = "frozen"
    /\ freezeTail' = tail
    /\ UNCHANGED
        << route, epoch, generation, writerStatus, selectedRoute,
           selectedGeneration, wakeReason, sourceEffects, enqueueAcks,
           terminalEffects, captured, ring, dequeued, released, head, tail,
           batch,
           batchPhase, replayed, replayFrontier, candidateBytes, verified,
           verifiedBytes, verifyFrontier, fullValidation >>

WakeAtTerminal(newPhase, oldStatus) ==
    IF Mutation = "stale_waiter" /\ oldStatus = "waiting"
      THEN "waiting"
      ELSE IF oldStatus \in {"selected", "waiting", "woken"}
        THEN "woken"
        ELSE oldStatus

TerminalWakeReason(newPhase, oldStatus, oldReason) ==
    IF Mutation = "stale_waiter" /\ oldStatus = "waiting"
      THEN oldReason
      ELSE IF oldStatus \in {"selected", "waiting", "woken"}
        THEN IF newPhase = "published" THEN "publish" ELSE "abort"
        ELSE oldReason

(***************************************************************************
 * Incremental VerifyBatch checks only the current batch interval.  Once   *
 * freeze has drained every ring and batch frontier, this distinct action  *
 * scans the complete candidate image against the native source image.     *
 *************************************************************************)
ValidateFullImage ==
    /\ phase = "frozen"
    /\ batchPhase = "idle"
    /\ head = freezeTail
    /\ tail = freezeTail
    /\ replayFrontier = freezeTail
    /\ verifyFrontier = freezeTail
    /\ captured = replayed
    /\ replayed = verified
    /\ released = verified
    /\ candidateBytes = SourceBytes
    /\ fullValidation' = [state |-> "validated", tail |-> tail]
    /\ UNCHANGED
        << phase, route, epoch, generation, writerStatus, selectedRoute,
           selectedGeneration, wakeReason, sourceEffects, enqueueAcks,
           terminalEffects, captured, ring, dequeued, released, head, tail,
           batch, batchPhase, replayed, replayFrontier, candidateBytes,
           verified, verifiedBytes, verifyFrontier, freezeTail >>

Publish ==
    /\ phase = "frozen"
    /\ batchPhase = "idle"
    /\ head = freezeTail
    /\ tail = freezeTail
    /\ replayFrontier = freezeTail
    /\ verifyFrontier = freezeTail
    /\ captured = replayed
    /\ replayed = verified
    /\ released = verified
    /\ IF Mutation \in {"skip_full_validation",
                         "corrupt_released_publish"}
          THEN TRUE
          ELSE /\ fullValidation.state = "validated"
               /\ fullValidation.tail = tail
    /\ phase' = "published"
    /\ route' = "candidate"
    /\ epoch' = epoch + 1
    /\ generation' = generation + 1
    /\ writerStatus' =
        [w \in Writers |-> WakeAtTerminal("published", writerStatus[w])]
    /\ wakeReason' =
        [w \in Writers |->
            TerminalWakeReason("published", writerStatus[w], wakeReason[w])]
    /\ UNCHANGED
        << selectedRoute, selectedGeneration, sourceEffects, enqueueAcks,
           terminalEffects, captured, ring, dequeued, released, head, tail,
           batch,
           batchPhase, replayed, replayFrontier, candidateBytes, verified,
           verifiedBytes, verifyFrontier, freezeTail, fullValidation >>

Abort ==
    /\ phase \in {"copying", "frozen"}
    /\ phase' = "aborted"
    /\ generation' = generation + 1
    /\ fullValidation' = [state |-> "not_validated", tail |-> 0]
    /\ writerStatus' =
        [w \in Writers |-> WakeAtTerminal("aborted", writerStatus[w])]
    /\ wakeReason' =
        [w \in Writers |->
            TerminalWakeReason("aborted", writerStatus[w], wakeReason[w])]
    /\ UNCHANGED
        << route, epoch, selectedRoute, selectedGeneration, sourceEffects,
           enqueueAcks, terminalEffects, captured, ring, dequeued, released,
           head, tail, batch, batchPhase, replayed, replayFrontier,
           candidateBytes, verified, verifiedBytes, verifyFrontier,
           freezeTail >>

CommitTerminal(w) ==
    /\ w \in Writers
    /\ phase \in TerminalPhases
    /\ writerStatus[w] = "selected"
    /\ selectedRoute[w] = route
    /\ selectedGeneration[w] = generation
    /\ writerStatus' = [writerStatus EXCEPT ![w] = "committed"]
    /\ terminalEffects' = Append(terminalEffects, w)
    /\ wakeReason' = [wakeReason EXCEPT ![w] = "none"]
    /\ UNCHANGED
        << phase, route, epoch, generation, selectedRoute,
           selectedGeneration, sourceEffects, enqueueAcks, captured, ring,
           dequeued, released, head, tail, batch, batchPhase, replayed,
           replayFrontier, candidateBytes, verified, verifiedBytes,
           verifyFrontier, freezeTail, fullValidation >>

Next ==
    \/ \E w \in Writers : SelectFresh(w)
    \/ \E w \in Writers : ReselectWoken(w)
    \/ \E w \in Writers : CommitSource(w)
    \/ \E w \in Writers : CommitSourceWhileFullMutant(w)
    \/ \E w \in Writers : BlockOnFull(w)
    \/ \E n \in 1..BatchSize : TakeBatch(n)
    \/ ReplayBatch
    \/ VerifyBatch
    \/ ReleaseBatch
    \/ Freeze
    \/ ValidateFullImage
    \/ Publish
    \/ Abort
    \/ \E w \in Writers : CommitTerminal(w)

Spec == Init /\ [][Next]_vars

(***************************************************************************
 * Safety properties.  None of these is a fairness or progress claim.     *
 *************************************************************************)
TypeOK ==
    /\ phase \in Phases
    /\ route \in Routes
    /\ epoch \in 1..2
    /\ generation \in 1..2
    /\ writerStatus \in [Writers -> WriterStates]
    /\ selectedRoute \in [Writers -> Routes]
    /\ selectedGeneration \in [Writers -> 0..2]
    /\ wakeReason \in [Writers -> WakeReasons]
    /\ sourceEffects \in Seq(Writers)
    /\ enqueueAcks \in Seq(Writers)
    /\ terminalEffects \in Seq(Writers)
    /\ captured \in Seq(Writers)
    /\ ring \in Seq(Writers)
    /\ dequeued \in Seq(Writers)
    /\ released \in Seq(Writers)
    /\ head \in 0..MaxWrites
    /\ tail \in 0..MaxWrites
    /\ batch \in Seq(Writers)
    /\ batchPhase \in BatchPhases
    /\ replayed \in Seq(Writers)
    /\ replayFrontier \in 0..(2 * MaxWrites)
    /\ candidateBytes \in Seq(Writers \cup {BaseByte})
    /\ verified \in Seq(Writers)
    /\ verifiedBytes \in Seq(Writers \cup {BaseByte})
    /\ verifyFrontier \in 0..(2 * MaxWrites)
    /\ freezeTail \in 0..MaxWrites
    /\ fullValidation \in FullValidationRecords

NoLostOrDuplicateDelta ==
    /\ captured = sourceEffects
    /\ NoDuplicates(captured)
    /\ captured = dequeued \o ring
    /\ tail = Len(captured)
    /\ head = Len(dequeued)
    /\ head <= tail

(***************************************************************************
 * Physical ring slots cease to own a payload at TakeBatch.  The persistent*
 * batch must then own the exact transferred suffix until ReleaseBatch.    *
 *************************************************************************)
PayloadCustody ==
    /\ captured = released \o batch \o ring
    /\ dequeued = released \o batch
    /\ NoDuplicates(released \o batch \o ring)

WriterEffectOnlyAfterEnqueue ==
    /\ sourceEffects = enqueueAcks
    /\ \A w \in Writers :
          w \in {sourceEffects[i] : i \in 1..Len(sourceEffects)} =>
            writerStatus[w] = "committed"

ReplayFIFOFrontier ==
    /\ replayFrontier = Len(replayed)
    /\ replayFrontier <= head
    /\ replayed = Prefix(captured, replayFrontier)
    /\ Len(candidateBytes) = replayFrontier + 1

ReleasedOnlyAfterVerify ==
    /\ verifyFrontier = Len(verified)
    /\ verifyFrontier <= replayFrontier
    /\ verified = Prefix(replayed, verifyFrontier)
    /\ verifiedBytes = <<BaseByte>> \o verified
    /\ Len(released) <= verifyFrontier
    /\ released = Prefix(verified, Len(released))

RingBounded ==
    /\ Len(ring) <= RingCapacity
    /\ Len(ring) = tail - head
    /\ Len(batch) <= BatchSize

BatchOwnership ==
    /\ CASE batchPhase = "idle" ->
              /\ batch = <<>>
              /\ head = Len(released)
              /\ replayFrontier = head
              /\ verifyFrontier = head
         [] batchPhase = "taken" ->
              /\ batch # <<>>
              /\ head = Len(released) + Len(batch)
              /\ replayFrontier = Len(released)
              /\ verifyFrontier = Len(released)
         [] batchPhase = "replayed" ->
              /\ batch # <<>>
              /\ head = Len(released) + Len(batch)
              /\ replayFrontier = head
              /\ verifyFrontier = Len(released)
         [] OTHER ->
              /\ batchPhase = "verified"
              /\ batch # <<>>
              /\ head = Len(released) + Len(batch)
              /\ replayFrontier = head
              /\ verifyFrontier = replayFrontier

WriterAccounting ==
    /\ NoDuplicates(sourceEffects \o terminalEffects)
    /\ \A w \in Writers :
          (writerStatus[w] = "committed") <=>
            (w \in {i \in Writers :
                      \/ i \in {sourceEffects[j] : j \in 1..Len(sourceEffects)}
                      \/ i \in {terminalEffects[j] : j \in 1..Len(terminalEffects)}})
    /\ \A w \in Writers :
          writerStatus[w] = "selected" =>
            /\ selectedRoute[w] = route
            /\ selectedGeneration[w] = generation
    /\ \A w \in Writers :
          writerStatus[w] = "waiting" => wakeReason[w] = "full"

FreezeAndPublishFrontier ==
    /\ phase \in {"frozen", "published"} =>
          /\ freezeTail = tail
          /\ verifyFrontier <= replayFrontier
          /\ replayFrontier <= head
          /\ head <= freezeTail
    /\ phase = "published" =>
          /\ route = "candidate"
          /\ epoch = 2
          /\ generation = 2
          /\ head = freezeTail
          /\ captured = replayed
          /\ replayed = verified
          /\ released = verified
    /\ phase = "aborted" =>
          /\ route = "source"
          /\ epoch = 1
          /\ generation = 2

(***************************************************************************
 * Batch evidence proves only the ranges named by verified.  The full scan *
 * is a separate immutable publication witness over the complete image.    *
 *************************************************************************)
FullValidationWitness ==
    fullValidation.state = "validated" =>
      /\ phase \in {"frozen", "published"}
      /\ fullValidation.tail = freezeTail
      /\ tail = freezeTail
      /\ head = tail
      /\ batchPhase = "idle"
      /\ captured = replayed
      /\ replayed = verified
      /\ released = verified
      /\ candidateBytes = SourceBytes

PublishRequiresFullValidation ==
    phase = "published" =>
      /\ fullValidation.state = "validated"
      /\ fullValidation.tail = freezeTail

PublishedFullImageExact ==
    phase = "published" => candidateBytes = SourceBytes

TerminalWaitersCanReselect ==
    /\ phase \in TerminalPhases =>
          \A w \in Writers : writerStatus[w] # "waiting"
    /\ \A w \in Writers :
          writerStatus[w] = "woken" /\ phase # "frozen" =>
            ENABLED ReselectWoken(w)
    /\ \A w \in Writers :
          writerStatus[w] = "woken" /\ phase \in TerminalPhases =>
            selectedGeneration[w] < generation

(***************************************************************************
 * Deliberately false reachability predicate for StreamingCatchupWitness.  *
 * It is not part of the canonical safety configuration.                  *
 *************************************************************************)
NoFullStreamingPublish ==
    ~(phase = "published" /\ tail = MaxWrites)

(***************************************************************************
 * Deliberately false witness that a producer can reuse the transferred    *
 * physical slot while its old payload remains owned by an inflight batch. *
 *************************************************************************)
NoInflightSlotReuse ==
    ~(batchPhase = "taken" /\ batch # <<>> /\
      Len(ring) = RingCapacity /\ tail = MaxWrites)

=============================================================================
