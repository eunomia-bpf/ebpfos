----------------------------- MODULE Admission -----------------------------
EXTENDS Naturals, Sequences, FiniteSets

(***************************************************************************
 * Bounded safety model for kernel-enforced component admission.           *
 *                                                                         *
 * One live file object starts outside the managed set.  A fixed-root       *
 * policy activates, FILE_ENROLL attaches the recomputed native identity,   *
 * and one-shot grants authorize Native -> V1 -> V2 publication.  A same-   *
 * root/same-realm rotation drains V2; a signed E3/E4 recovery pair bridges *
 * the old policy and eventually publishes E4.                             *
 *                                                                         *
 * Control actions refine to stutter.  Only FILE_ENROLL, Ready -> Publish,  *
 * Acquire, and Execute are visible in AbstractAdmissionSpec.  There is no  *
 * fairness: waiting and recovery completion are reachability witnesses,    *
 * not liveness claims.  This model does not prove PKCS#7, SHA-256, the BPF *
 * verifier, the C implementation, crashes, or cross-boot rollback.         *
 *************************************************************************)

CONSTANT Mutation

Mutations ==
    {"none",
     "untrusted_root", "wrong_realm", "policy_rollback",
     "wrong_previous_record", "activate_with_legacy",
     "fake_native_identity", "unadmitted_publish",
     "copyout_orphan", "seal_without_reservation", "owner_mismatch",
     "seal_stale_policy", "wrong_program_digest", "wrong_map_digest",
     "wrong_contract_digest", "authority_amplification",
     "ordinary_nonatomic_claim", "wrong_predecessor", "stale_claim",
     "pair_partial_claim", "pair_bad_chain",
     "draining_execute", "wait_holds_gate",
     "legacy_commit_after_activation", "arm_copyout",
     "old_arm_publish", "rotate_while_staged",
     "content_grant_confusion", "fd_rebind",
     "publish_unready_e4", "double_consume"}

ASSUME Mutation \in Mutations

GoodRoot == "root"
BadRoot == "attacker_root"
NoRoot == "no_root"
Roots == {GoodRoot, BadRoot, NoRoot}

GoodRealm == "realm"
BadRealm == "other_realm"
NoRealm == "no_realm"
Realms == {GoodRealm, BadRealm, NoRealm}

P1 == "policy_record_1"
P2 == "policy_record_2"
BadPrevious == "bad_previous_record"
NoPolicy == "no_policy"
PolicyRecords == {P1, P2, BadPrevious, NoPolicy}

GV1 == "grant_v1"
GV2 == "grant_v2"
GE3 == "grant_e3"
GE4 == "grant_e4"
NoGrant == "no_grant"
Grants == {GV1, GV2, GE3, GE4}

NativeContent == "native_content"
V1Content == "v1_content"
V2Content == "v2_content"
E3Content == "e3_content"
E4Content == "e4_content"
OtherContent == "forged_content"
NoContent == "no_content"
Contents ==
    {NativeContent, V1Content, V2Content, E3Content, E4Content,
     OtherContent, NoContent}

NoDigest == "no_digest"
OtherDigest == "attacker_digest"
ExpectedProgramDigest(g) ==
    CASE g = GV1 -> "program_digest_v1"
      [] g = GV2 -> "program_digest_v2"
      [] g = GE3 -> "program_digest_e3"
      [] OTHER   -> "program_digest_e4"
ExpectedMapDigest(g) ==
    CASE g = GV1 -> "map_digest_v1"
      [] g = GV2 -> "map_digest_v2"
      [] g = GE3 -> "map_digest_e3"
      [] OTHER   -> "map_digest_e4"
ExpectedContractDigest(g) ==
    CASE g = GV1 -> "contract_digest_v1"
      [] g = GV2 -> "contract_digest_v2"
      [] g = GE3 -> "contract_digest_e3"
      [] OTHER   -> "contract_digest_e4"
ArtifactDigests ==
    {NoDigest, OtherDigest}
    \cup {ExpectedProgramDigest(g) : g \in Grants}
    \cup {ExpectedMapDigest(g) : g \in Grants}
    \cup {ExpectedContractDigest(g) : g \in Grants}

GrantIds == {"grant_id_v1", "grant_id_v2", "grant_id_e3", "grant_id_e4"}
IdentityValues == Contents \cup GrantIds

ExpectedOwner(g) ==
    CASE g = GV1 -> "owner_v1"
      [] g = GV2 -> "owner_v2"
      [] g = GE3 -> "owner_e3"
      [] OTHER   -> "owner_e4"

OtherOwner == "foreign_owner"
Owners == {ExpectedOwner(g) : g \in Grants} \cup {OtherOwner}

GrantId(g) ==
    CASE g = GV1 -> "grant_id_v1"
      [] g = GV2 -> "grant_id_v2"
      [] g = GE3 -> "grant_id_e3"
      [] OTHER   -> "grant_id_e4"

GrantContent(g) ==
    CASE g = GV1 -> V1Content
      [] g = GV2 -> V2Content
      [] g = GE3 -> E3Content
      [] OTHER   -> E4Content

GrantPolicyGeneration(g) == IF g \in {GV1, GV2} THEN 1 ELSE 2
GrantPolicyRecord(g) == IF g \in {GV1, GV2} THEN P1 ELSE P2

GrantPredecessorContent(g) ==
    CASE g = GV1 -> NativeContent
      [] g = GV2 -> V1Content
      [] g = GE3 -> V2Content
      [] OTHER   -> E3Content

GrantPredecessorPolicy(g) ==
    CASE g = GV1 -> P1
      [] g = GV2 -> P1
      [] g = GE3 -> P1
      [] OTHER   -> P2

GrantAuthority(g) == 1
PolicyAuthorityCeiling == 2

PreCall == "pre_rotation_call"
PostCall == "post_rotation_call"
Calls == {PreCall, PostCall}

PolicyModes == {"inactive", "active"}
RouteStates ==
    {"unmanaged", "native_open", "bpf_open", "draining", "e3_open",
     "fenced_failed", "legacy_bpf"}
ProgramStates == {"unlabeled", "sealing", "sealed"}
StoredGrantStates ==
    {"absent", "fresh", "staged", "staged_recovery", "consumed", "burned"}
QueriedGrantStates == StoredGrantStates \cup {"stale"}
TxnKinds == {"none", "ordinary", "recovery"}
TxnPhases == {"none", "ready", "pair_ready", "e3_active", "e4_ready"}
CallStates == {"ready", "waiting", "acquired", "executed"}
LegacyTxnStates ==
    {"none", "begun", "committed_before", "rejected", "committed_after"}

SeqElements(s) == {s[i] : i \in 1..Len(s)}
NoDuplicates(s) ==
    \A i, j \in 1..Len(s) : i # j => s[i] # s[j]

OtherGrant(g) == IF g = GV1 THEN GV2 ELSE GV1

EmptyTxn ==
    [kind |-> "none", phase |-> "none", grant |-> NoGrant,
     content |-> NoContent, predContent |-> NoContent,
     predPolicy |-> NoPolicy, refHeld |-> FALSE,
     e3 |-> NoGrant, e4 |-> NoGrant]

VARIABLES
    policy,
    route,
    grants,
    txn,
    calls,
    executionLog,
    legacy,
    flags

vars == <<policy, route, grants, txn, calls, executionLog, legacy, flags>>

Init ==
    /\ policy =
        [mode |-> "inactive", root |-> NoRoot, realm |-> NoRealm,
         generation |-> 0, record |-> NoPolicy, previous |-> NoPolicy,
         history |-> <<>>]
    /\ route =
        [managed |-> FALSE, state |-> "unmanaged", epoch |-> 0,
         content |-> NoContent, policyGeneration |-> 0,
         policyRecord |-> NoPolicy, grant |-> NoGrant,
         authority |-> 0, instance |-> "no_route_instance",
         nativeVerified |-> FALSE, neverRetired |-> TRUE,
         contentLog |-> <<>>, epochLog |-> <<>>,
         policyLog |-> <<>>, grantLog |-> <<>>]
    /\ grants =
        [g \in Grants |->
            [program |-> "unlabeled", state |-> "absent",
             issued |-> FALSE, fdOpen |-> FALSE,
             sourceFdsOpen |-> TRUE,
             capturedRoot |-> NoRoot, capturedRealm |-> NoRealm,
             capturedGeneration |-> 0, capturedRecord |-> NoPolicy,
             programDigest |-> NoDigest, mapDigest |-> NoDigest,
             contractDigest |-> NoDigest,
             authority |-> 0, policyMatchedAtSeal |-> FALSE,
             owner |-> ExpectedOwner(g), soleProgram |-> TRUE,
             externalWriter |-> FALSE]]
    /\ txn = EmptyTxn
    /\ calls =
        [c \in Calls |->
            [state |-> "ready", boundContent |-> NoContent,
             boundPolicy |-> NoPolicy, gateHeld |-> FALSE,
             acquiredOnce |-> FALSE]]
    /\ executionLog = <<>>
    /\ legacy =
        [txn |-> "none", bindingLive |-> FALSE,
         publishedAfterActivation |-> FALSE]
    /\ flags =
        [sealRollbackSeen |-> FALSE,
         concurrentSealRejected |-> FALSE,
         duplicateGrantIssued |-> FALSE,
         staleObserved |-> FALSE,
         invalidPairRejected |-> FALSE,
         rotateBusyObserved |-> FALSE,
         waitSeen |-> FALSE,
         retrySeen |-> FALSE,
         oldArmRejected |-> FALSE,
         armInputCopied |-> FALSE,
         armCopyout |-> FALSE,
         e4ReadyWitness |-> FALSE,
         fdReuseSeen |-> FALSE,
         fdReuseTarget |-> NoGrant]

(***************************************************************************
 * Derived policy, owner, and grant predicates.                            *
 *************************************************************************)
CurrentPolicyMatchesGrant(g) ==
    /\ policy.mode = "active"
    /\ policy.root = GoodRoot
    /\ policy.realm = GoodRealm
    /\ policy.generation = GrantPolicyGeneration(g)
    /\ policy.record = GrantPolicyRecord(g)

OwnerExact(g) ==
    /\ grants[g].owner = ExpectedOwner(g)
    /\ grants[g].soleProgram
    /\ ~grants[g].externalWriter

EffectiveGrantState(g) ==
    IF grants[g].state = "fresh" /\
       (grants[g].capturedGeneration # policy.generation \/
        grants[g].capturedRecord # policy.record \/
        grants[g].capturedRoot # policy.root \/
        grants[g].capturedRealm # policy.realm)
    THEN "stale"
    ELSE grants[g].state

StagedGrants ==
    {g \in Grants : grants[g].state \in {"staged", "staged_recovery"}}

SealOrderReady(g) ==
    CASE g = GV1 -> route.state = "native_open"
      [] g = GV2 -> grants[GV1].program = "sealed"
      [] g = GE3 -> route.state = "draining"
      [] OTHER   -> grants[GE3].program = "sealed"

PredecessorMatches(g) ==
    /\ route.content = GrantPredecessorContent(g)
    /\ route.policyRecord = GrantPredecessorPolicy(g)

RecoveryChainMatches ==
    /\ route.state = "draining"
    /\ route.content = V2Content
    /\ route.policyRecord = P1
    /\ GrantPredecessorContent(GE3) = route.content
    /\ GrantPredecessorPolicy(GE3) = route.policyRecord
    /\ GrantPredecessorContent(GE4) = GrantContent(GE3)
    /\ GrantPredecessorPolicy(GE4) = GrantPolicyRecord(GE3)

(***************************************************************************
 * Legacy publication and activation share the publication gate.          *
 *************************************************************************)
LegacyBegin ==
    /\ policy.mode = "inactive"
    /\ legacy.txn = "none"
    /\ legacy' = [legacy EXCEPT !.txn = "begun"]
    /\ UNCHANGED <<policy, route, grants, txn, calls, executionLog, flags>>

LegacyCommitBeforeActivation ==
    /\ policy.mode = "inactive"
    /\ legacy.txn = "begun"
    /\ legacy' =
        [legacy EXCEPT !.txn = "committed_before", !.bindingLive = TRUE]
    /\ UNCHANGED <<policy, route, grants, txn, calls, executionLog, flags>>

RemoveLegacyBinding ==
    /\ policy.mode = "inactive"
    /\ legacy.bindingLive
    /\ legacy' =
        [legacy EXCEPT !.txn = "none", !.bindingLive = FALSE]
    /\ UNCHANGED <<policy, route, grants, txn, calls, executionLog, flags>>

ActivatePolicy ==
    /\ policy.mode = "inactive"
    /\ (~legacy.bindingLive \/ Mutation = "activate_with_legacy")
    /\ policy' =
        [mode |-> "active",
         root |-> IF Mutation = "untrusted_root" THEN BadRoot ELSE GoodRoot,
         realm |-> IF Mutation = "wrong_realm" THEN BadRealm ELSE GoodRealm,
         generation |-> 1, record |-> P1, previous |-> NoPolicy,
         history |-> <<P1>>]
    /\ UNCHANGED <<route, grants, txn, calls, executionLog, legacy, flags>>

LegacyCommitAfterActivation ==
    /\ policy.mode = "active"
    /\ legacy.txn = "begun"
    /\ IF Mutation = "legacy_commit_after_activation"
          THEN legacy' =
              [legacy EXCEPT !.txn = "committed_after",
                             !.bindingLive = TRUE,
                             !.publishedAfterActivation = TRUE]
          ELSE legacy' = [legacy EXCEPT !.txn = "rejected"]
    /\ UNCHANGED <<policy, route, grants, txn, calls, executionLog, flags>>

(***************************************************************************
 * FILE_ENROLL is the only entry into the managed set.                     *
 *************************************************************************)
FileEnroll ==
    /\ policy.mode = "active"
    /\ policy.generation = 1
    /\ ~route.managed
    /\ route.state = "unmanaged"
    /\ route' =
        [route EXCEPT
            !.managed = TRUE,
            !.state = "native_open",
            !.epoch = 1,
            !.content = IF Mutation = "fake_native_identity"
                         THEN OtherContent ELSE NativeContent,
            !.policyGeneration = policy.generation,
            !.policyRecord = policy.record,
            !.grant = NoGrant,
            !.authority = 0,
            !.instance = "route_instance_1",
            !.nativeVerified = Mutation # "fake_native_identity",
            !.contentLog =
                <<IF Mutation = "fake_native_identity"
                  THEN OtherContent ELSE NativeContent>>,
            !.epochLog = <<1>>,
            !.policyLog = <<policy.record>>,
            !.grantLog = <<NoGrant>>]
    /\ UNCHANGED <<policy, grants, txn, calls, executionLog, legacy, flags>>

PublishUnadmittedMutant ==
    /\ Mutation = "unadmitted_publish"
    /\ policy.mode = "active"
    /\ route.state = "native_open"
    /\ route' =
        [route EXCEPT
            !.state = "bpf_open",
            !.epoch = @ + 1,
            !.content = V1Content,
            !.policyGeneration = policy.generation,
            !.policyRecord = policy.record,
            !.grant = NoGrant,
            !.authority = 1,
            !.contentLog = Append(@, V1Content),
            !.epochLog = Append(@, route.epoch + 1),
            !.policyLog = Append(@, policy.record),
            !.grantLog = Append(@, NoGrant)]
    /\ UNCHANGED <<policy, grants, txn, calls, executionLog, legacy, flags>>

(***************************************************************************
 * SEALING reserves program identity before copyout.                       *
 *************************************************************************)
CorruptOwner(g) ==
    /\ Mutation = "owner_mismatch"
    /\ g \in Grants
    /\ grants[g].program = "unlabeled"
    /\ grants' =
        [grants EXCEPT ![g].owner = OtherOwner,
                       ![g].soleProgram = FALSE,
                       ![g].externalWriter = TRUE]
    /\ UNCHANGED <<policy, route, txn, calls, executionLog, legacy, flags>>

BeginSeal(g) ==
    /\ g \in Grants
    /\ route.managed
    /\ grants[g].program = "unlabeled"
    /\ grants[g].state = "absent"
    /\ SealOrderReady(g)
    /\ (CurrentPolicyMatchesGrant(g) \/ Mutation = "seal_stale_policy")
    /\ (OwnerExact(g) \/ Mutation = "owner_mismatch")
    /\ grants' =
        [grants EXCEPT
            ![g].program = "sealing",
            ![g].capturedRoot = GoodRoot,
            ![g].capturedRealm = GoodRealm,
            ![g].capturedGeneration = GrantPolicyGeneration(g),
            ![g].capturedRecord = GrantPolicyRecord(g),
            ![g].programDigest =
                IF Mutation = "wrong_program_digest"
                THEN OtherDigest ELSE ExpectedProgramDigest(g),
            ![g].mapDigest =
                IF Mutation = "wrong_map_digest"
                THEN OtherDigest ELSE ExpectedMapDigest(g),
            ![g].contractDigest =
                IF Mutation = "wrong_contract_digest"
                THEN OtherDigest ELSE ExpectedContractDigest(g),
            ![g].authority =
                IF Mutation = "authority_amplification"
                THEN PolicyAuthorityCeiling + 1 ELSE GrantAuthority(g),
            ![g].policyMatchedAtSeal = CurrentPolicyMatchesGrant(g)]
    /\ UNCHANGED <<policy, route, txn, calls, executionLog, legacy, flags>>

ConcurrentSealAttempt(g) ==
    /\ g \in Grants
    /\ grants[g].program = "sealing"
    /\ flags' =
        [flags EXCEPT
            !.concurrentSealRejected = TRUE,
            !.duplicateGrantIssued =
                IF Mutation = "seal_without_reservation" THEN TRUE ELSE @]
    /\ UNCHANGED <<policy, route, grants, txn, calls, executionLog, legacy>>

SealCopyoutSuccess(g) ==
    /\ g \in Grants
    /\ grants[g].program = "sealing"
    /\ grants' =
        [grants EXCEPT ![g].program = "sealed", ![g].state = "fresh",
                       ![g].issued = TRUE, ![g].fdOpen = TRUE]
    /\ UNCHANGED <<policy, route, txn, calls, executionLog, legacy, flags>>

SealCopyoutFault(g) ==
    /\ g \in Grants
    /\ grants[g].program = "sealing"
    /\ IF Mutation = "copyout_orphan"
          THEN grants' =
              [grants EXCEPT ![g].program = "sealed",
                             ![g].state = "fresh",
                             ![g].issued = FALSE,
                             ![g].fdOpen = FALSE]
          ELSE grants' =
              [grants EXCEPT
                  ![g].program = "unlabeled", ![g].state = "absent",
                  ![g].issued = FALSE, ![g].fdOpen = FALSE,
                  ![g].capturedRoot = NoRoot,
                  ![g].capturedRealm = NoRealm,
                  ![g].capturedGeneration = 0,
                  ![g].capturedRecord = NoPolicy,
                  ![g].programDigest = NoDigest,
                  ![g].mapDigest = NoDigest,
                  ![g].contractDigest = NoDigest,
                  ![g].authority = 0,
                  ![g].policyMatchedAtSeal = FALSE]
    /\ flags' = [flags EXCEPT !.sealRollbackSeen = TRUE]
    /\ UNCHANGED <<policy, route, txn, calls, executionLog, legacy>>

CloseSourceFds(g) ==
    /\ g \in Grants
    /\ grants[g].program = "sealed"
    /\ grants[g].sourceFdsOpen
    /\ grants' = [grants EXCEPT ![g].sourceFdsOpen = FALSE]
    /\ UNCHANGED <<policy, route, txn, calls, executionLog, legacy, flags>>

(***************************************************************************
 * Ordinary BEGIN validates and claims under one gate acquisition.         *
 *************************************************************************)
BeginOrdinary(g) ==
    /\ g \in {GV1, GV2}
    /\ txn.kind = "none"
    /\ grants[g].fdOpen
    /\ EffectiveGrantState(g) = "fresh"
    /\ CurrentPolicyMatchesGrant(g)
    /\ OwnerExact(g)
    /\ (PredecessorMatches(g) \/ Mutation = "wrong_predecessor")
    /\ txn' =
        [kind |-> "ordinary", phase |-> "ready", grant |-> g,
         content |-> GrantContent(g), predContent |-> route.content,
         predPolicy |-> route.policyRecord, refHeld |-> TRUE,
         e3 |-> NoGrant, e4 |-> NoGrant]
    /\ grants' =
        IF Mutation = "ordinary_nonatomic_claim"
        THEN grants
        ELSE [grants EXCEPT ![g].state = "staged"]
    /\ UNCHANGED <<policy, route, calls, executionLog, legacy, flags>>

BeginStaleClaimMutant(g) ==
    /\ Mutation = "stale_claim"
    /\ g \in {GV1, GV2}
    /\ txn.kind = "none"
    /\ grants[g].fdOpen
    /\ EffectiveGrantState(g) = "stale"
    /\ txn' =
        [kind |-> "ordinary", phase |-> "ready", grant |-> g,
         content |-> GrantContent(g), predContent |-> route.content,
         predPolicy |-> route.policyRecord, refHeld |-> TRUE,
         e3 |-> NoGrant, e4 |-> NoGrant]
    /\ grants' = [grants EXCEPT ![g].state = "staged"]
    /\ UNCHANGED <<policy, route, calls, executionLog, legacy, flags>>

CloseClaimedGrant(g) ==
    /\ g \in Grants
    /\ txn.refHeld
    /\ grants[g].state \in {"staged", "staged_recovery"}
    /\ grants[g].fdOpen
    /\ grants' = [grants EXCEPT ![g].fdOpen = FALSE]
    /\ UNCHANGED <<policy, route, txn, calls, executionLog, legacy, flags>>

ReuseClosedGrantFd(g) ==
    /\ g \in Grants
    /\ txn.refHeld
    /\ ~grants[g].fdOpen
    /\ flags' =
        [flags EXCEPT !.fdReuseSeen = TRUE,
                       !.fdReuseTarget = OtherGrant(g)]
    /\ txn' =
        IF Mutation = "fd_rebind" /\ txn.kind = "ordinary" /\ txn.grant = g
        THEN [txn EXCEPT !.grant = OtherGrant(g)]
        ELSE txn
    /\ UNCHANGED <<policy, route, grants, calls, executionLog, legacy>>

AbortOrdinary ==
    /\ txn.kind = "ordinary"
    /\ txn.phase = "ready"
    /\ grants[txn.grant].state = "staged"
    /\ grants' = [grants EXCEPT ![txn.grant].state = "burned"]
    /\ txn' = EmptyTxn
    /\ UNCHANGED <<policy, route, calls, executionLog, legacy, flags>>

PublishOrdinary ==
    /\ txn.kind = "ordinary"
    /\ txn.phase = "ready"
    /\ grants[txn.grant].state = "staged"
    /\ CurrentPolicyMatchesGrant(txn.grant)
    /\ route.content = txn.predContent
    /\ route.policyRecord = txn.predPolicy
    /\ PredecessorMatches(txn.grant)
    /\ OwnerExact(txn.grant)
    /\ route.epoch < 5
    /\ route' =
        [route EXCEPT
            !.state = "bpf_open",
            !.epoch = @ + 1,
            !.content =
                IF Mutation = "content_grant_confusion"
                THEN GrantId(txn.grant) ELSE GrantContent(txn.grant),
            !.policyGeneration = policy.generation,
            !.policyRecord = policy.record,
            !.grant = txn.grant,
            !.authority = grants[txn.grant].authority,
            !.contentLog =
                Append(@, IF Mutation = "content_grant_confusion"
                          THEN GrantId(txn.grant)
                          ELSE GrantContent(txn.grant)),
            !.epochLog = Append(@, route.epoch + 1),
            !.policyLog = Append(@, policy.record),
            !.grantLog = Append(@, txn.grant)]
    /\ grants' = [grants EXCEPT ![txn.grant].state = "consumed"]
    /\ txn' = EmptyTxn
    /\ UNCHANGED <<policy, calls, executionLog, legacy, flags>>

ReuseConsumedGrantMutant(g) ==
    /\ Mutation = "double_consume"
    /\ g \in Grants
    /\ grants[g].state = "consumed"
    /\ route.epoch < 5
    /\ route' =
        [route EXCEPT
            !.state = "bpf_open",
            !.epoch = @ + 1,
            !.content = GrantContent(g),
            !.policyGeneration = grants[g].capturedGeneration,
            !.policyRecord = grants[g].capturedRecord,
            !.grant = g,
            !.authority = grants[g].authority,
            !.contentLog = Append(@, GrantContent(g)),
            !.epochLog = Append(@, route.epoch + 1),
            !.policyLog = Append(@, grants[g].capturedRecord),
            !.grantLog = Append(@, g)]
    /\ UNCHANGED <<policy, grants, txn, calls, executionLog, legacy, flags>>

(***************************************************************************
 * Rotation closes Acquire, while a call that already captured V2 drains. *
 *************************************************************************)
AcquireBeforeRotation ==
    /\ calls[PreCall].state = "ready"
    /\ route.state = "bpf_open"
    /\ route.content = V2Content
    /\ route.policyRecord = P1
    /\ policy.record = P1
    /\ calls' =
        [calls EXCEPT
            ![PreCall].state = "acquired",
            ![PreCall].boundContent = route.content,
            ![PreCall].boundPolicy = route.policyRecord,
            ![PreCall].acquiredOnce = TRUE]
    /\ UNCHANGED <<policy, route, grants, txn, executionLog, legacy, flags>>

RotatePolicy ==
    /\ policy.mode = "active"
    /\ policy.generation = 1
    /\ route.managed
    /\ (StagedGrants = {} \/ Mutation = "rotate_while_staged")
    /\ policy' =
        [mode |-> "active", root |-> policy.root, realm |-> policy.realm,
         generation |-> IF Mutation = "policy_rollback" THEN 1 ELSE 2,
         record |-> P2,
         previous |-> IF Mutation = "wrong_previous_record"
                      THEN BadPrevious ELSE P1,
         history |-> Append(policy.history, P2)]
    /\ route' = [route EXCEPT !.state = "draining"]
    /\ flags' =
        [flags EXCEPT !.staleObserved =
            \/ @
            \/ \E g \in Grants : grants[g].state = "fresh" /\
                   grants[g].capturedRecord = P1]
    /\ UNCHANGED <<grants, txn, calls, executionLog, legacy>>

AcquireWhileDraining ==
    /\ route.state = "draining"
    /\ calls[PostCall].state = "ready"
    /\ calls' =
        [calls EXCEPT
            ![PostCall].state = "waiting",
            ![PostCall].gateHeld = Mutation = "wait_holds_gate"]
    /\ flags' = [flags EXCEPT !.waitSeen = TRUE]
    /\ UNCHANGED <<policy, route, grants, txn, executionLog, legacy>>

ExecuteWaitingMutant ==
    /\ Mutation = "draining_execute"
    /\ route.state = "draining"
    /\ calls[PostCall].state = "waiting"
    /\ calls' =
        [calls EXCEPT
            ![PostCall].state = "executed",
            ![PostCall].boundContent = route.content,
            ![PostCall].boundPolicy = route.policyRecord]
    /\ executionLog' = Append(executionLog, PostCall)
    /\ UNCHANGED <<policy, route, grants, txn, legacy, flags>>

ExecuteAcquired(c) ==
    /\ c \in Calls
    /\ calls[c].state = "acquired"
    /\ c \notin SeqElements(executionLog)
    /\ calls' = [calls EXCEPT ![c].state = "executed"]
    /\ executionLog' = Append(executionLog, c)
    /\ UNCHANGED <<policy, route, grants, txn, legacy, flags>>

(***************************************************************************
 * E3/E4 validation and claim is atomic.  ARM_V2 is input-only.            *
 *************************************************************************)
BeginRecoveryPair ==
    /\ txn.kind = "none"
    /\ policy.generation = 2
    /\ grants[GE3].fdOpen
    /\ grants[GE4].fdOpen
    /\ EffectiveGrantState(GE3) = "fresh"
    /\ EffectiveGrantState(GE4) = "fresh"
    /\ CurrentPolicyMatchesGrant(GE3)
    /\ CurrentPolicyMatchesGrant(GE4)
    /\ OwnerExact(GE3)
    /\ OwnerExact(GE4)
    /\ (RecoveryChainMatches \/ Mutation = "pair_bad_chain")
    /\ txn' =
        [kind |-> "recovery", phase |-> "pair_ready",
         grant |-> NoGrant, content |-> E3Content,
         predContent |-> route.content, predPolicy |-> route.policyRecord,
         refHeld |-> TRUE, e3 |-> GE3, e4 |-> GE4]
    /\ grants' =
        IF Mutation = "pair_partial_claim"
        THEN [grants EXCEPT ![GE3].state = "staged"]
        ELSE [grants EXCEPT ![GE3].state = "staged",
                            ![GE4].state = "staged"]
    /\ UNCHANGED <<policy, route, calls, executionLog, legacy, flags>>

RejectInvalidPair ==
    /\ txn.kind = "none"
    /\ policy.generation = 2
    /\ grants[GE3].fdOpen
    /\ grants[GE4].fdOpen
    /\ EffectiveGrantState(GE3) = "fresh"
    /\ EffectiveGrantState(GE4) = "fresh"
    /\ ~RecoveryChainMatches
    /\ flags' = [flags EXCEPT !.invalidPairRejected = TRUE]
    /\ UNCHANGED <<policy, route, grants, txn, calls, executionLog, legacy>>

AttemptRotateWhileStaged ==
    /\ policy.mode = "active"
    /\ StagedGrants # {}
    /\ flags' = [flags EXCEPT !.rotateBusyObserved = TRUE]
    /\ UNCHANGED <<policy, route, grants, txn, calls, executionLog, legacy>>

AbortRecoveryBeforeArm ==
    /\ txn.kind = "recovery"
    /\ txn.phase = "pair_ready"
    /\ grants[GE3].state = "staged"
    /\ grants[GE4].state = "staged"
    /\ grants' =
        [grants EXCEPT ![GE3].state = "burned", ![GE4].state = "burned"]
    /\ txn' = EmptyTxn
    /\ UNCHANGED <<policy, route, calls, executionLog, legacy, flags>>

AttemptOldArm ==
    /\ txn.kind = "recovery"
    /\ txn.phase = "pair_ready"
    /\ grants[GE3].state = "staged"
    /\ grants[GE4].state = "staged"
    /\ IF Mutation = "old_arm_publish"
          THEN /\ route' =
                    [route EXCEPT
                        !.state = "e3_open", !.epoch = @ + 1,
                        !.content = E3Content,
                        !.policyGeneration = policy.generation,
                        !.policyRecord = policy.record,
                        !.grant = GE3,
                        !.authority = grants[GE3].authority,
                        !.contentLog = Append(@, E3Content),
                        !.epochLog = Append(@, route.epoch + 1),
                        !.policyLog = Append(@, policy.record),
                        !.grantLog = Append(@, GE3)]
               /\ grants' =
                    [grants EXCEPT ![GE3].state = "consumed",
                                   ![GE4].state = "staged_recovery"]
               /\ txn' = [txn EXCEPT !.phase = "e3_active"]
               /\ flags' =
                    [flags EXCEPT !.armCopyout = TRUE,
                                   !.armInputCopied = FALSE]
          ELSE /\ flags' = [flags EXCEPT !.oldArmRejected = TRUE]
               /\ UNCHANGED <<route, grants, txn>>
    /\ UNCHANGED <<policy, calls, executionLog, legacy>>

ArmV2 ==
    /\ txn.kind = "recovery"
    /\ txn.phase = "pair_ready"
    /\ grants[GE3].state = "staged"
    /\ grants[GE4].state = "staged"
    /\ policy.generation = 2
    /\ route.state = "draining"
    /\ route.content = txn.predContent
    /\ route.policyRecord = txn.predPolicy
    /\ RecoveryChainMatches
    /\ OwnerExact(GE3)
    /\ OwnerExact(GE4)
    /\ route.epoch < 5
    /\ route' =
        [route EXCEPT
            !.state = "e3_open", !.epoch = @ + 1,
            !.content = E3Content,
            !.policyGeneration = policy.generation,
            !.policyRecord = policy.record,
            !.grant = GE3,
            !.authority = grants[GE3].authority,
            !.contentLog = Append(@, E3Content),
            !.epochLog = Append(@, route.epoch + 1),
            !.policyLog = Append(@, policy.record),
            !.grantLog = Append(@, GE3)]
    /\ grants' =
        [grants EXCEPT ![GE3].state = "consumed",
                       ![GE4].state = "staged_recovery"]
    /\ txn' = [txn EXCEPT !.phase = "e3_active"]
    /\ flags' =
        [flags EXCEPT !.armInputCopied = TRUE,
                       !.armCopyout = Mutation = "arm_copyout"]
    /\ UNCHANGED <<policy, calls, executionLog, legacy>>

RetryWaiting ==
    /\ calls[PostCall].state = "waiting"
    /\ route.state \in {"e3_open", "bpf_open"}
    /\ route.policyRecord = policy.record
    /\ calls' =
        [calls EXCEPT
            ![PostCall].state = "acquired",
            ![PostCall].boundContent = route.content,
            ![PostCall].boundPolicy = route.policyRecord,
            ![PostCall].gateHeld = FALSE,
            ![PostCall].acquiredOnce = TRUE]
    /\ flags' = [flags EXCEPT !.retrySeen = TRUE]
    /\ UNCHANGED <<policy, route, grants, txn, executionLog, legacy>>

MarkRecoveryReady ==
    /\ txn.kind = "recovery"
    /\ txn.phase = "e3_active"
    /\ grants[GE4].state = "staged_recovery"
    /\ txn' = [txn EXCEPT !.phase = "e4_ready"]
    /\ flags' = [flags EXCEPT !.e4ReadyWitness = TRUE]
    /\ UNCHANGED <<policy, route, grants, calls, executionLog, legacy>>

PublishE4 ==
    /\ txn.kind = "recovery"
    /\ txn.phase = "e4_ready"
    /\ flags.e4ReadyWitness
    /\ grants[GE4].state = "staged_recovery"
    /\ route.state = "e3_open"
    /\ route.content = E3Content
    /\ route.policyRecord = P2
    /\ CurrentPolicyMatchesGrant(GE4)
    /\ OwnerExact(GE4)
    /\ route.epoch < 5
    /\ route' =
        [route EXCEPT
            !.state = "bpf_open", !.epoch = @ + 1,
            !.content = E4Content,
            !.policyGeneration = policy.generation,
            !.policyRecord = policy.record,
            !.grant = GE4,
            !.authority = grants[GE4].authority,
            !.contentLog = Append(@, E4Content),
            !.epochLog = Append(@, route.epoch + 1),
            !.policyLog = Append(@, policy.record),
            !.grantLog = Append(@, GE4)]
    /\ grants' = [grants EXCEPT ![GE4].state = "consumed"]
    /\ txn' = EmptyTxn
    /\ UNCHANGED <<policy, calls, executionLog, legacy, flags>>

PublishUnreadyE4Mutant ==
    /\ Mutation = "publish_unready_e4"
    /\ txn.kind = "recovery"
    /\ txn.phase = "e3_active"
    /\ ~flags.e4ReadyWitness
    /\ grants[GE4].state = "staged_recovery"
    /\ route.epoch < 5
    /\ route' =
        [route EXCEPT
            !.state = "bpf_open", !.epoch = @ + 1,
            !.content = E4Content,
            !.policyGeneration = policy.generation,
            !.policyRecord = policy.record,
            !.grant = GE4,
            !.authority = grants[GE4].authority,
            !.contentLog = Append(@, E4Content),
            !.epochLog = Append(@, route.epoch + 1),
            !.policyLog = Append(@, policy.record),
            !.grantLog = Append(@, GE4)]
    /\ grants' = [grants EXCEPT ![GE4].state = "consumed"]
    /\ txn' = EmptyTxn
    /\ UNCHANGED <<policy, calls, executionLog, legacy, flags>>

FailRecoveryAfterArm ==
    /\ txn.kind = "recovery"
    /\ txn.phase \in {"e3_active", "e4_ready"}
    /\ grants[GE3].state = "consumed"
    /\ grants[GE4].state = "staged_recovery"
    /\ grants' = [grants EXCEPT ![GE4].state = "burned"]
    /\ txn' = EmptyTxn
    /\ route' = [route EXCEPT !.state = "fenced_failed"]
    /\ UNCHANGED <<policy, calls, executionLog, legacy, flags>>

(***************************************************************************
 * Next contains canonical actions plus independently gated broken actions. *
 *************************************************************************)
Next ==
    \/ LegacyBegin
    \/ LegacyCommitBeforeActivation
    \/ RemoveLegacyBinding
    \/ ActivatePolicy
    \/ LegacyCommitAfterActivation
    \/ FileEnroll
    \/ PublishUnadmittedMutant
    \/ \E g \in Grants : CorruptOwner(g)
    \/ \E g \in Grants : BeginSeal(g)
    \/ \E g \in Grants : ConcurrentSealAttempt(g)
    \/ \E g \in Grants : SealCopyoutSuccess(g)
    \/ \E g \in Grants : SealCopyoutFault(g)
    \/ \E g \in Grants : CloseSourceFds(g)
    \/ \E g \in {GV1, GV2} : BeginOrdinary(g)
    \/ \E g \in {GV1, GV2} : BeginStaleClaimMutant(g)
    \/ \E g \in Grants : CloseClaimedGrant(g)
    \/ \E g \in Grants : ReuseClosedGrantFd(g)
    \/ AbortOrdinary
    \/ PublishOrdinary
    \/ \E g \in Grants : ReuseConsumedGrantMutant(g)
    \/ AcquireBeforeRotation
    \/ RotatePolicy
    \/ AcquireWhileDraining
    \/ ExecuteWaitingMutant
    \/ \E c \in Calls : ExecuteAcquired(c)
    \/ BeginRecoveryPair
    \/ RejectInvalidPair
    \/ AttemptRotateWhileStaged
    \/ AbortRecoveryBeforeArm
    \/ AttemptOldArm
    \/ ArmV2
    \/ RetryWaiting
    \/ MarkRecoveryReady
    \/ PublishE4
    \/ PublishUnreadyE4Mutant
    \/ FailRecoveryAfterArm

Spec == Init /\ [][Next]_vars

(***************************************************************************
 * Canonical safety invariants.                                            *
 *************************************************************************)
TypeOK ==
    /\ policy \in
        [mode : PolicyModes, root : Roots, realm : Realms,
         generation : 0..2, record : PolicyRecords,
         previous : PolicyRecords, history : Seq({P1, P2})]
    /\ route \in
        [managed : BOOLEAN, state : RouteStates, epoch : 0..5,
         content : IdentityValues, policyGeneration : 0..2,
         policyRecord : PolicyRecords, grant : Grants \cup {NoGrant},
         authority : 0..(PolicyAuthorityCeiling + 1),
         instance : {"no_route_instance", "route_instance_1"},
         nativeVerified : BOOLEAN, neverRetired : BOOLEAN,
         contentLog : Seq(IdentityValues), epochLog : Seq(0..5),
         policyLog : Seq(PolicyRecords),
         grantLog : Seq(Grants \cup {NoGrant})]
    /\ grants \in
        [Grants ->
            [program : ProgramStates, state : StoredGrantStates,
             issued : BOOLEAN, fdOpen : BOOLEAN, sourceFdsOpen : BOOLEAN,
             capturedRoot : Roots, capturedRealm : Realms,
             capturedGeneration : 0..2,
             capturedRecord : PolicyRecords,
             programDigest : ArtifactDigests,
             mapDigest : ArtifactDigests,
             contractDigest : ArtifactDigests,
             authority : 0..(PolicyAuthorityCeiling + 1),
             policyMatchedAtSeal : BOOLEAN,
             owner : Owners, soleProgram : BOOLEAN,
             externalWriter : BOOLEAN]]
    /\ txn \in
        [kind : TxnKinds, phase : TxnPhases,
         grant : Grants \cup {NoGrant}, content : Contents,
         predContent : IdentityValues, predPolicy : PolicyRecords,
         refHeld : BOOLEAN, e3 : Grants \cup {NoGrant},
         e4 : Grants \cup {NoGrant}]
    /\ calls \in
        [Calls ->
            [state : CallStates, boundContent : IdentityValues,
             boundPolicy : PolicyRecords, gateHeld : BOOLEAN,
             acquiredOnce : BOOLEAN]]
    /\ executionLog \in Seq(Calls)
    /\ legacy \in
        [txn : LegacyTxnStates, bindingLive : BOOLEAN,
         publishedAfterActivation : BOOLEAN]
    /\ flags \in
        [sealRollbackSeen : BOOLEAN, concurrentSealRejected : BOOLEAN,
         duplicateGrantIssued : BOOLEAN, staleObserved : BOOLEAN,
         invalidPairRejected : BOOLEAN, rotateBusyObserved : BOOLEAN,
         waitSeen : BOOLEAN, retrySeen : BOOLEAN,
         oldArmRejected : BOOLEAN, armInputCopied : BOOLEAN,
         armCopyout : BOOLEAN, e4ReadyWitness : BOOLEAN,
         fdReuseSeen : BOOLEAN, fdReuseTarget : Grants \cup {NoGrant}]

PolicyChainTrusted ==
    /\ policy.mode = "inactive" =>
          /\ policy.root = NoRoot
          /\ policy.realm = NoRealm
          /\ policy.generation = 0
          /\ policy.record = NoPolicy
          /\ policy.previous = NoPolicy
          /\ policy.history = <<>>
    /\ policy.mode = "active" =>
          /\ policy.root = GoodRoot
          /\ policy.realm = GoodRealm
          /\ policy.generation \in 1..2
          /\ IF policy.generation = 1
                THEN /\ policy.record = P1
                     /\ policy.previous = NoPolicy
                     /\ policy.history = <<P1>>
                ELSE /\ policy.record = P2
                     /\ policy.previous = P1
                     /\ policy.history = <<P1, P2>>

ManagedNativeIdentity ==
    /\ ~route.managed =>
          /\ route.state = "unmanaged"
          /\ route.epoch = 0
          /\ route.content = NoContent
          /\ route.policyGeneration = 0
          /\ route.policyRecord = NoPolicy
          /\ route.grant = NoGrant
          /\ route.contentLog = <<>>
          /\ route.epochLog = <<>>
          /\ route.policyLog = <<>>
          /\ route.grantLog = <<>>
    /\ route.managed =>
          /\ policy.mode = "active"
          /\ route.instance = "route_instance_1"
          /\ route.nativeVerified
          /\ route.neverRetired
          /\ Len(route.contentLog) >= 1
          /\ route.contentLog[1] = NativeContent
          /\ route.epochLog[1] = 1
          /\ route.policyLog[1] = P1
          /\ route.grantLog[1] = NoGrant
    /\ route.state = "native_open" =>
          /\ route.managed
          /\ route.content = NativeContent
          /\ route.policyGeneration = 1
          /\ route.policyRecord = P1
          /\ route.grant = NoGrant

PublishedBindingsAdmitted ==
    /\ \A i \in 1..Len(route.contentLog) :
          IF route.contentLog[i] = NativeContent
          THEN route.grantLog[i] = NoGrant
          ELSE /\ route.grantLog[i] \in Grants
               /\ route.contentLog[i] = GrantContent(route.grantLog[i])
    /\ route.state \in {"bpf_open", "e3_open", "fenced_failed"} =>
          /\ route.grant \in Grants
          /\ route.content = GrantContent(route.grant)
          /\ grants[route.grant].state = "consumed"
    /\ route.state = "draining" =>
          \/ /\ route.content = NativeContent
             /\ route.grant = NoGrant
          \/ /\ route.grant \in Grants
             /\ route.content = GrantContent(route.grant)
             /\ grants[route.grant].state = "consumed"

AtomicRouteBinding ==
    /\ Len(route.contentLog) = Len(route.epochLog)
    /\ Len(route.contentLog) = Len(route.policyLog)
    /\ Len(route.contentLog) = Len(route.grantLog)
    /\ route.managed <=> Len(route.contentLog) > 0
    /\ route.managed =>
          /\ route.epoch = route.epochLog[Len(route.epochLog)]
          /\ route.content = route.contentLog[Len(route.contentLog)]
          /\ route.policyRecord = route.policyLog[Len(route.policyLog)]
          /\ route.grant = route.grantLog[Len(route.grantLog)]
          /\ route.epoch = Len(route.epochLog)
          /\ \A i \in 1..Len(route.epochLog) : route.epochLog[i] = i

SealRollbackExact ==
    /\ \A g \in Grants :
          /\ grants[g].program = "unlabeled" =>
                /\ grants[g].state = "absent"
                /\ ~grants[g].issued
                /\ ~grants[g].fdOpen
                /\ grants[g].capturedRoot = NoRoot
                /\ grants[g].capturedRealm = NoRealm
                /\ grants[g].capturedGeneration = 0
                /\ grants[g].capturedRecord = NoPolicy
                /\ grants[g].programDigest = NoDigest
                /\ grants[g].mapDigest = NoDigest
                /\ grants[g].contractDigest = NoDigest
                /\ grants[g].authority = 0
                /\ ~grants[g].policyMatchedAtSeal
          /\ grants[g].program = "sealing" =>
                /\ grants[g].state = "absent"
                /\ ~grants[g].issued
                /\ ~grants[g].fdOpen
          /\ grants[g].state # "absent" =>
                /\ grants[g].program = "sealed"
                /\ grants[g].issued
          /\ grants[g].fdOpen => grants[g].issued
    /\ ~flags.duplicateGrantIssued

GrantPolicyAtSeal ==
    \A g \in Grants :
      grants[g].program \in {"sealing", "sealed"} =>
        /\ grants[g].capturedRoot = GoodRoot
        /\ grants[g].capturedRealm = GoodRealm
        /\ grants[g].capturedGeneration = GrantPolicyGeneration(g)
        /\ grants[g].capturedRecord = GrantPolicyRecord(g)
        /\ grants[g].policyMatchedAtSeal

ArtifactIdentity ==
    \A g \in Grants :
      grants[g].program \in {"sealing", "sealed"} =>
        /\ grants[g].programDigest = ExpectedProgramDigest(g)
        /\ grants[g].mapDigest = ExpectedMapDigest(g)
        /\ grants[g].contractDigest = ExpectedContractDigest(g)

OwnerIdentity ==
    \A g \in Grants :
      grants[g].program \in {"sealing", "sealed"} => OwnerExact(g)

AuthorityNonAmplification ==
    /\ \A g \in Grants : grants[g].authority <= PolicyAuthorityCeiling
    /\ route.authority <= PolicyAuthorityCeiling

ContentAndGrantSeparate ==
    /\ GrantIds \cap Contents = {}
    /\ \A g \in Grants : GrantId(g) # GrantContent(g)
    /\ route.content \in Contents
    /\ route.grant \in Grants => route.content = GrantContent(route.grant)

OneShotGrant ==
    /\ NoDuplicates(route.grantLog)
    /\ \A g \in Grants :
          /\ grants[g].state = "consumed" =>
                Cardinality({i \in 1..Len(route.grantLog) :
                               route.grantLog[i] = g}) = 1
          /\ grants[g].state \in
                {"absent", "fresh", "staged", "staged_recovery", "burned"}
                => g \notin SeqElements(route.grantLog)

OrdinaryClaimAtomic ==
    /\ txn.kind = "ordinary" =>
          /\ txn.phase = "ready"
          /\ txn.grant \in {GV1, GV2}
          /\ txn.refHeld
          /\ grants[txn.grant].state = "staged"
          /\ txn.content = GrantContent(txn.grant)
    /\ \A g \in {GV1, GV2} :
          grants[g].state = "staged" =>
            \/ /\ txn.kind = "ordinary"
               /\ txn.grant = g
            \/ /\ txn.kind = "recovery"
               /\ g \in {txn.e3, txn.e4}

TxnReferenceStable ==
    txn.kind = "ordinary" =>
      /\ txn.grant \in {GV1, GV2}
      /\ txn.content = GrantContent(txn.grant)
      /\ txn.refHeld

FullPublicationOrder == <<NativeContent, V1Content, V2Content, E3Content, E4Content>>
FullPolicyOrder == <<P1, P1, P1, P2, P2>>

ExactPredecessor ==
    /\ route.contentLog = SubSeq(FullPublicationOrder, 1, Len(route.contentLog))
    /\ route.policyLog = SubSeq(FullPolicyOrder, 1, Len(route.policyLog))
    /\ txn.kind = "ordinary" =>
          /\ txn.predContent = GrantPredecessorContent(txn.grant)
          /\ txn.predPolicy = GrantPredecessorPolicy(txn.grant)
          /\ route.content = txn.predContent
          /\ route.policyRecord = txn.predPolicy

StagedPolicyCurrent ==
    \A g \in StagedGrants :
      /\ grants[g].capturedRoot = policy.root
      /\ grants[g].capturedRealm = policy.realm
      /\ grants[g].capturedGeneration = policy.generation
      /\ grants[g].capturedRecord = policy.record

StaleNeverClaimed == StagedPolicyCurrent

PolicyPublicationLinearization ==
    /\ route.state \in {"native_open", "bpf_open", "e3_open",
                          "fenced_failed"} =>
          /\ route.policyGeneration = policy.generation
          /\ route.policyRecord = policy.record
    /\ route.state = "draining" =>
          /\ policy.generation = 2
          /\ policy.record = P2
          /\ route.policyGeneration = 1
          /\ route.policyRecord = P1

WaitersDropGate ==
    \A c \in Calls : calls[c].state = "waiting" => ~calls[c].gateHeld

DrainAcquireSafety ==
    /\ route.state = "draining" =>
          calls[PostCall].state \in {"ready", "waiting"}
    /\ calls[PostCall].state \in {"acquired", "executed"} =>
          /\ calls[PostCall].acquiredOnce
          /\ calls[PostCall].boundPolicy = P2
          /\ calls[PostCall].boundContent \in {E3Content, E4Content}
          /\ flags.waitSeen
          /\ flags.retrySeen
    /\ calls[PreCall].state \in {"acquired", "executed"} =>
          /\ calls[PreCall].acquiredOnce
          /\ calls[PreCall].boundPolicy = P1
          /\ calls[PreCall].boundContent = V2Content
    /\ NoDuplicates(executionLog)
    /\ \A c \in Calls :
          c \in SeqElements(executionLog) <=> calls[c].state = "executed"
    /\ \A c \in SeqElements(executionLog) : calls[c].acquiredOnce

CompleteMediation ==
    policy.mode = "active" =>
      /\ ~legacy.bindingLive
      /\ ~legacy.publishedAfterActivation
      /\ legacy.txn # "committed_after"

ArmInputOnly ==
    /\ ~flags.armCopyout
    /\ GE3 \in SeqElements(route.grantLog) => flags.armInputCopied

RecoveryPairAtomic ==
    /\ txn.kind = "recovery" =>
          /\ txn.refHeld
          /\ txn.e3 = GE3
          /\ txn.e4 = GE4
          /\ GrantId(txn.e3) # GrantId(txn.e4)
          /\ IF txn.phase = "pair_ready"
                THEN /\ grants[GE3].state = "staged"
                     /\ grants[GE4].state = "staged"
                ELSE /\ txn.phase \in {"e3_active", "e4_ready"}
                     /\ grants[GE3].state = "consumed"
                     /\ grants[GE4].state = "staged_recovery"
    /\ grants[GE3].state = "burned" => grants[GE4].state = "burned"
    /\ grants[GE4].state = "burned" /\ grants[GE3].state = "consumed" =>
          route.state = "fenced_failed"

RecoveryChainExact ==
    txn.kind = "recovery" =>
      /\ txn.e3 = GE3
      /\ txn.e4 = GE4
      /\ txn.predContent = V2Content
      /\ txn.predPolicy = P1

RecoveryReadyBeforePublish ==
    /\ grants[GE4].state = "consumed" => flags.e4ReadyWitness
    /\ E4Content \in SeqElements(route.contentLog) =>
          /\ flags.e4ReadyWitness
          /\ grants[GE3].state = "consumed"

(***************************************************************************
 * Refinement map: waiting is an abstract ready call.  Gate, policy, seal,  *
 * claim, abort, rotation, and recovery preparation steps are all hidden.  *
 *************************************************************************)
AbstractCallState(c) ==
    IF calls[c].state = "waiting" THEN "ready" ELSE calls[c].state

AbstractCalls == [c \in Calls |-> AbstractCallState(c)]
AbstractBindings == [c \in Calls |-> calls[c].boundContent]
AbstractBindingPolicies == [c \in Calls |-> calls[c].boundPolicy]

abstractVars ==
    <<route.managed, route.content, route.policyRecord, route.epoch,
      route.contentLog, AbstractCalls, AbstractBindings,
      AbstractBindingPolicies, executionLog>>

AbstractInit ==
    /\ ~route.managed
    /\ route.content = NoContent
    /\ route.policyRecord = NoPolicy
    /\ route.epoch = 0
    /\ route.contentLog = <<>>
    /\ AbstractCalls = [c \in Calls |-> "ready"]
    /\ AbstractBindings = [c \in Calls |-> NoContent]
    /\ AbstractBindingPolicies = [c \in Calls |-> NoPolicy]
    /\ executionLog = <<>>

AbstractEnroll ==
    /\ ~route.managed
    /\ route.managed'
    /\ route.content' = NativeContent
    /\ route.policyRecord' = P1
    /\ route.epoch' = 1
    /\ route.contentLog' = <<NativeContent>>
    /\ UNCHANGED
        <<AbstractCalls, AbstractBindings, AbstractBindingPolicies,
          executionLog>>

AbstractPublish(g) ==
    /\ g \in Grants
    /\ route.managed
    /\ route.managed'
    /\ route.content' = GrantContent(g)
    /\ route.policyRecord' = GrantPolicyRecord(g)
    /\ route.epoch' = route.epoch + 1
    /\ route.contentLog' = Append(route.contentLog, GrantContent(g))
    /\ UNCHANGED
        <<AbstractCalls, AbstractBindings, AbstractBindingPolicies,
          executionLog>>

AbstractAcquire(c) ==
    /\ c \in Calls
    /\ AbstractCalls[c] = "ready"
    /\ AbstractCalls' = [AbstractCalls EXCEPT ![c] = "acquired"]
    /\ AbstractBindings' =
        [AbstractBindings EXCEPT ![c] = route.content]
    /\ AbstractBindingPolicies' =
        [AbstractBindingPolicies EXCEPT ![c] = route.policyRecord]
    /\ UNCHANGED
        <<route.managed, route.content, route.policyRecord, route.epoch,
          route.contentLog, executionLog>>

AbstractExecute(c) ==
    /\ c \in Calls
    /\ AbstractCalls[c] = "acquired"
    /\ AbstractCalls' = [AbstractCalls EXCEPT ![c] = "executed"]
    /\ executionLog' = Append(executionLog, c)
    /\ UNCHANGED
        <<route.managed, route.content, route.policyRecord, route.epoch,
          route.contentLog, AbstractBindings, AbstractBindingPolicies>>

AbstractNext ==
    \/ AbstractEnroll
    \/ \E g \in Grants : AbstractPublish(g)
    \/ \E c \in Calls : AbstractAcquire(c)
    \/ \E c \in Calls : AbstractExecute(c)

AbstractAdmissionSpec ==
    AbstractInit /\ [][AbstractNext]_abstractVars

(***************************************************************************
 * Deliberately false predicates used only by reachability configurations. *
 *************************************************************************)
NoOrdinaryWitness ==
    ~( /\ route.state = "bpf_open"
       /\ route.contentLog = <<NativeContent, V1Content, V2Content>>
       /\ route.policyLog = <<P1, P1, P1>>
       /\ grants[GV1].state = "consumed"
       /\ grants[GV2].state = "consumed"
       /\ ~grants[GV1].sourceFdsOpen
       /\ ~grants[GV2].sourceFdsOpen )

NoRecoveryRotationWitness ==
    ~( /\ policy.history = <<P1, P2>>
       /\ route.state = "bpf_open"
       /\ route.contentLog = FullPublicationOrder
       /\ grants[GE3].state = "consumed"
       /\ grants[GE4].state = "consumed"
       /\ flags.rotateBusyObserved
       /\ flags.oldArmRejected
       /\ flags.armInputCopied
       /\ ~flags.armCopyout
       /\ flags.waitSeen
       /\ flags.retrySeen
       /\ calls[PreCall].state = "executed"
       /\ calls[PreCall].boundContent = V2Content
       /\ calls[PreCall].boundPolicy = P1
       /\ calls[PostCall].state = "executed"
       /\ calls[PostCall].boundContent \in {E3Content, E4Content}
       /\ calls[PostCall].boundPolicy = P2 )

NoRollbackAndLegacyWitness ==
    ~( /\ policy.mode = "active"
       /\ legacy.txn = "rejected"
       /\ flags.sealRollbackSeen
       /\ grants[GV1].program = "unlabeled"
       /\ grants[GV1].state = "absent"
       /\ route.state = "native_open" )

NoStaleWitness ==
    ~( /\ policy.record = P2
       /\ route.state = "draining"
       /\ flags.staleObserved
       /\ grants[GV1].state = "fresh"
       /\ EffectiveGrantState(GV1) = "stale" )

NoFdLifetimeWitness ==
    ~( /\ route.content = V1Content
       /\ grants[GV1].state = "consumed"
       /\ ~grants[GV1].sourceFdsOpen
       /\ ~grants[GV1].fdOpen
       /\ flags.fdReuseSeen
       /\ flags.fdReuseTarget = GV2 )

=============================================================================
