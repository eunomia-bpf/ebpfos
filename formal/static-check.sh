#!/bin/sh
# This is a structural fallback, not a TLA+ parser or model checker.
set -eu

ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
SPEC="$ROOT/EpochReplace.tla"
CFG="$ROOT/EpochReplace.cfg"
MUTANTS="$ROOT/check-mutants.sh"
STREAM_SPEC="$ROOT/StreamingCatchup.tla"
STREAM_CFG="$ROOT/StreamingCatchup.cfg"
STREAM_CHECK="$ROOT/check-streaming.sh"
RECOVERY_SPEC="$ROOT/RecoveryAdmission.tla"
RECOVERY_CFG="$ROOT/RecoveryAdmission.cfg"
RECOVERY_CHECK="$ROOT/check-recovery.sh"
ADMISSION_SPEC="$ROOT/Admission.tla"
ADMISSION_CFG="$ROOT/Admission.cfg"
ADMISSION_CHECK="$ROOT/check-admission.sh"
SPLIT_SPEC="$ROOT/ProviderSplit.tla"
SPLIT_CFG="$ROOT/ProviderSplit.cfg"
SPLIT_CHECK="$ROOT/check-provider-split.sh"

test -s "$SPEC"
test -s "$CFG"
test -x "$MUTANTS"
test -s "$STREAM_SPEC"
test -s "$STREAM_CFG"
test -x "$STREAM_CHECK"
test -s "$RECOVERY_SPEC"
test -s "$RECOVERY_CFG"
test -x "$RECOVERY_CHECK"
test -s "$ADMISSION_SPEC"
test -s "$ADMISSION_CFG"
test -x "$ADMISSION_CHECK"
test -s "$SPLIT_SPEC"
test -s "$SPLIT_CFG"
test -x "$SPLIT_CHECK"
grep -q '^Init ==' "$SPEC"
grep -q '^Next ==' "$SPEC"
grep -q '^Spec ==' "$SPEC"
grep -q '^SPECIFICATION Spec$' "$CFG"
grep -q '^AbstractHistorySpec ==' "$SPEC"
grep -q '^PROPERTY AbstractHistorySpec$' "$CFG"

awk '/^INVARIANT / { print $2 }' "$CFG" |
while IFS= read -r invariant; do
    grep -q "^${invariant} ==" "$SPEC" || {
        echo "missing invariant definition: $invariant" >&2
        exit 1
    }
done

for action in Invoke CommitActive BeginReplace ReplayOne FreezeFrontier \
              CommitReplacement AbortReplacement ArmE3 AcquireE3 CommitE3 \
              AcquireE3BeforeMutation AcquireE3BetweenMutationAndFence \
              AcquireE3AfterFenceMutant MutateE3 FenceE3 \
              DrainDiscardBeginE4 ReplayE3Delta \
              PublishE4AndRetry; do
    grep -q "^${action}" "$SPEC" || {
        echo "missing action: $action" >&2
        exit 1
    }
done

grep -q 'epochHistory.*Append' "$SPEC" || {
    echo "fresh-epoch witness not found" >&2
    exit 1
}
grep -q 'CandidateRights.*\\subseteq.*capRights' "$SPEC"
grep -q '^GhostValue.*Len(opLog)' "$SPEC"
if grep -q '^[[:space:]]*value,' "$SPEC"; then
    echo "writable ghost value variable found" >&2
    exit 1
fi
grep -Fq '![c] = e3State + 1' "$SPEC"
grep -Fq '[] OTHER                  -> e4State + 1' "$SPEC"
grep -q 'faultPhase.*"mutated"' "$SPEC"
grep -q 'fenceAcquireIndex.*Len(e3AcquireLog)' "$SPEC"
grep -q 'e3MapState.*"discarded"' "$SPEC"
grep -q 'recoveryLog = e3DeltaLog' "$SPEC"
grep -q 'retryCount.*0..1' "$SPEC"
if grep -Eq '(^|[^A-Za-z0-9_])(WF_|SF_)' "$SPEC"; then
    echo "fairness operator found in safety-only model" >&2
    exit 1
fi

for mutant in MutantFenceAfterAcquire MutantPublishNoEpoch \
              MutantRewriteBaseClearDelta; do
    test -s "$ROOT/$mutant.cfg"
done

grep -q '^Init ==' "$STREAM_SPEC"
grep -q '^Next ==' "$STREAM_SPEC"
grep -q '^Spec ==' "$STREAM_SPEC"
grep -q '^SPECIFICATION Spec$' "$STREAM_CFG"

awk '/^INVARIANT / { print $2 }' "$STREAM_CFG" |
while IFS= read -r invariant; do
    grep -q "^${invariant} ==" "$STREAM_SPEC" || {
        echo "missing streaming invariant definition: $invariant" >&2
        exit 1
    }
done

for action in SelectFresh ReselectWoken CommitSource \
              CommitSourceWhileFullMutant BlockOnFull TakeBatch ReplayBatch \
              VerifyBatch ReleaseBatch Freeze ValidateFullImage Publish \
              Abort CommitTerminal; do
    grep -q "^${action}" "$STREAM_SPEC" || {
        echo "missing streaming action: $action" >&2
        exit 1
    }
done

grep -Fq 'Len(ring) < RingCapacity' "$STREAM_SPEC"
grep -Fq 'n \in 1..BatchSize' "$STREAM_SPEC"
grep -Fq 'candidateBytes = SourceBytes' "$STREAM_SPEC"
grep -Fq 'ENABLED ReselectWoken(w)' "$STREAM_SPEC"
grep -Fq 'captured = replayed' "$STREAM_SPEC"
grep -Fq 'replayed = verified' "$STREAM_SPEC"
grep -Fq 'captured = released \o batch \o ring' "$STREAM_SPEC"
grep -Fq 'dequeued = released \o batch' "$STREAM_SPEC"
grep -Fq 'fullValidation.state = "validated"' "$STREAM_SPEC"
grep -q '^ValidateFullImage ==' "$STREAM_SPEC"
if grep -q 'GhostValue' "$STREAM_SPEC"; then
    echo "ghost value found in evidence-driven streaming model" >&2
    exit 1
fi
if grep -Eq '(^|[^A-Za-z0-9_])(WF_|SF_)' "$STREAM_SPEC"; then
    echo "fairness operator found in streaming safety-only model" >&2
    exit 1
fi

for mutant in StreamingMutantLostDelta StreamingMutantDuplicateReplay \
              StreamingMutantDropBatchPayload \
              StreamingMutantUnverifiedOwnershipDrop \
              StreamingMutantFullRingCommit StreamingMutantStaleWaiter \
              StreamingMutantSkipFullValidation \
              StreamingMutantCorruptReleasedPublish; do
    test -s "$ROOT/$mutant.cfg"
done
test -s "$ROOT/StreamingCatchupWitness.cfg"
test -s "$ROOT/StreamingOwnershipWitness.cfg"

grep -q '^Init ==' "$RECOVERY_SPEC"
grep -q '^Next ==' "$RECOVERY_SPEC"
grep -q '^Spec ==' "$RECOVERY_SPEC"
grep -q '^SPECIFICATION Spec$' "$RECOVERY_CFG"
grep -q '^AbstractHistorySpec ==' "$RECOVERY_SPEC"
grep -q '^PROPERTY AbstractHistorySpec$' "$RECOVERY_CFG"

awk '/^INVARIANT / { print $2 }' "$RECOVERY_CFG" |
while IFS= read -r invariant; do
    grep -q "^${invariant} ==" "$RECOVERY_SPEC" || {
        echo "missing recovery invariant definition: $invariant" >&2
        exit 1
    }
done

for action in PrepareRecovery PublishRecoverableE3 AcquireBeforeMarker \
              AcquireBetweenMutationAndFence AcquireAfterFenceMutant \
              EnterE3Mutex CommitE3 CommitWhileFullMutant \
              BackpressureOnFull ReleaseToken FaultPrivateMutation \
              OpenRaceWindow FenceAdmissions DrainTokens BeginE4Rebuild \
              ReplayOneDelta MarkE4Ready PublishE4 \
              PublishUnpreparedE4Mutant AcquireRetry EnterRetryMutex \
              CommitRetry AcquireSecondRetryMutant; do
    grep -q "^${action}" "$RECOVERY_SPEC" || {
        echo "missing recovery action: $action" >&2
        exit 1
    }
done

grep -Fq 'canonicalBase = BaseImage' "$RECOVERY_SPEC"
grep -Fq 'Len(deltaLog) < LogCapacity' "$RECOVERY_SPEC"
grep -Fq 'Len(deltaLog) = LogCapacity' "$RECOVERY_SPEC"
grep -Fq 'boundProvider[c] = "e3"' "$RECOVERY_SPEC"
grep -Fq 'boundEpoch[c] = e3Epoch' "$RECOVERY_SPEC"
grep -Fq 'forensicAcquireId = acquireId[FaultCall]' "$RECOVERY_SPEC"
grep -Fq 'e4Image = canonicalBase \o frozenDelta' "$RECOVERY_SPEC"
grep -Fq 'retryInvocation[FaultCall] = FaultCall' "$RECOVERY_SPEC"
if grep -Eq '(^|[^A-Za-z0-9_])(WF_|SF_)' "$RECOVERY_SPEC"; then
    echo "fairness operator found in recovery safety-only model" >&2
    exit 1
fi

for mutant in RecoveryMutantFenceBeforeRace \
              RecoveryMutantPostFenceAcquire RecoveryMutantMutableBase \
              RecoveryMutantLostDelta RecoveryMutantReorderedDelta \
              RecoveryMutantPublishUnpreparedE4 RecoveryMutantStaleEpoch \
              RecoveryMutantFaultAttemptCommitted RecoveryMutantDoubleRetry \
              RecoveryMutantCapacityOverflow; do
    test -s "$ROOT/$mutant.cfg"
done
test -s "$ROOT/RecoveryAdmissionRaceWitness.cfg"
test -s "$ROOT/RecoveryAdmissionFullWitness.cfg"

grep -q '^Init ==' "$ADMISSION_SPEC"
grep -q '^Next ==' "$ADMISSION_SPEC"
grep -q '^Spec ==' "$ADMISSION_SPEC"
grep -q '^SPECIFICATION Spec$' "$ADMISSION_CFG"
grep -q '^AbstractAdmissionSpec ==' "$ADMISSION_SPEC"
grep -q '^PROPERTY AbstractAdmissionSpec$' "$ADMISSION_CFG"

awk '/^INVARIANT / { print $2 }' "$ADMISSION_CFG" |
while IFS= read -r invariant; do
    grep -q "^${invariant} ==" "$ADMISSION_SPEC" || {
        echo "missing admission invariant definition: $invariant" >&2
        exit 1
    }
done

for action in LegacyBegin LegacyCommitBeforeActivation RemoveLegacyBinding \
              ActivatePolicy LegacyCommitAfterActivation FileEnroll \
              PublishUnadmittedMutant CorruptOwner BeginSeal \
              ConcurrentSealAttempt SealCopyoutSuccess SealCopyoutFault \
              CloseSourceFds BeginOrdinary BeginStaleClaimMutant \
              CloseClaimedGrant ReuseClosedGrantFd AbortOrdinary \
              PublishOrdinary ReuseConsumedGrantMutant \
              AcquireBeforeRotation RotatePolicy AcquireWhileDraining \
              ExecuteWaitingMutant ExecuteAcquired BeginRecoveryPair \
              RejectInvalidPair AttemptRotateWhileStaged \
              AbortRecoveryBeforeArm AttemptOldArm ArmV2 RetryWaiting \
              MarkRecoveryReady PublishE4 PublishUnreadyE4Mutant \
              FailRecoveryAfterArm; do
    grep -q "^${action}" "$ADMISSION_SPEC" || {
        echo "missing admission action: $action" >&2
        exit 1
    }
done

grep -Fq 'route.managed' "$ADMISSION_SPEC"
grep -Fq 'nativeVerified' "$ADMISSION_SPEC"
grep -Fq 'program = "sealing"' "$ADMISSION_SPEC"
grep -Fq 'programDigest = ExpectedProgramDigest(g)' "$ADMISSION_SPEC"
grep -Fq 'mapDigest = ExpectedMapDigest(g)' "$ADMISSION_SPEC"
grep -Fq 'contractDigest = ExpectedContractDigest(g)' "$ADMISSION_SPEC"
grep -Fq 'EffectiveGrantState(g)' "$ADMISSION_SPEC"
grep -Fq 'StagedGrants = {}' "$ADMISSION_SPEC"
grep -Fq 'gateHeld = FALSE' "$ADMISSION_SPEC"
grep -Fq 'flags.armInputCopied' "$ADMISSION_SPEC"
grep -Fq 'grants[GE4].state = "staged_recovery"' "$ADMISSION_SPEC"
grep -Fq 'GrantId(g) # GrantContent(g)' "$ADMISSION_SPEC"
if grep -Eq '(^|[^A-Za-z0-9_])(WF_|SF_)' "$ADMISSION_SPEC"; then
    echo "fairness operator found in admission safety-only model" >&2
    exit 1
fi

for mutant in AdmissionMutantUntrustedRoot AdmissionMutantWrongRealm \
              AdmissionMutantPolicyRollback AdmissionMutantWrongPrevious \
              AdmissionMutantActivateWithLegacy AdmissionMutantFakeNative \
              AdmissionMutantUnadmittedPublish AdmissionMutantCopyoutOrphan \
              AdmissionMutantSealWithoutReservation \
              AdmissionMutantOwnerMismatch AdmissionMutantSealStalePolicy \
              AdmissionMutantWrongProgramDigest \
              AdmissionMutantWrongMapDigest \
              AdmissionMutantWrongContractDigest \
              AdmissionMutantAuthorityAmplification \
              AdmissionMutantOrdinaryNonatomicClaim \
              AdmissionMutantWrongPredecessor AdmissionMutantStaleClaim \
              AdmissionMutantPairPartial AdmissionMutantPairBadChain \
              AdmissionMutantDrainingExecute AdmissionMutantWaitHoldsGate \
              AdmissionMutantLegacyCommit AdmissionMutantArmCopyout \
              AdmissionMutantOldArmPublish AdmissionMutantRotateWhileStaged \
              AdmissionMutantContentGrantConfusion AdmissionMutantFdRebind \
              AdmissionMutantPublishUnreadyE4 \
              AdmissionMutantDoubleConsume; do
    test -s "$ROOT/$mutant.cfg"
done
for witness in AdmissionOrdinaryWitness AdmissionRecoveryWitness \
               AdmissionRollbackWitness AdmissionStaleWitness \
               AdmissionFdWitness; do
    test -s "$ROOT/$witness.cfg"
done

grep -q '^Init ==' "$SPLIT_SPEC"
grep -q '^Next ==' "$SPLIT_SPEC"
grep -q '^Spec ==' "$SPLIT_SPEC"
grep -q '^SPECIFICATION Spec$' "$SPLIT_CFG"
grep -q '^AbstractTraceSpec ==' "$SPLIT_SPEC"
grep -q '^PROPERTY AbstractTraceSpec$' "$SPLIT_CFG"

awk '/^INVARIANT / { print $2 }' "$SPLIT_CFG" |
while IFS= read -r invariant; do
    grep -q "^${invariant} ==" "$SPLIT_SPEC" || {
        echo "missing provider-split invariant definition: $invariant" >&2
        exit 1
    }
done

for action in CombinedAppend PrepareSplit ReplaySplitDelta AcquireOld \
              CompleteOld PublishPair WriterCommit ReaderApply FaultReader \
              RecoverReaderOne ReadObserve RetireOld AcquireRole CompleteRole \
              SealCheckpoint RejectInvalidRestore RejectTransitionInput \
              RollbackPartialConversion ExecutePrivateConversion \
              RestoreTransition; do
    grep -q "^${action}" "$SPLIT_SPEC" || {
        echo "missing provider-split action: $action" >&2
        exit 1
    }
done

grep -Fq 'readGateOpen =>' "$SPLIT_SPEC"
grep -Fq 'readerImage = Prefix(appHistory, readerFrontier)' "$SPLIT_SPEC"
grep -Fq '(readerRights \cup writerRights) \subseteq {"read", "append"}' "$SPLIT_SPEC"
grep -Fq 'writerReplayCount = 0' "$SPLIT_SPEC"
grep -Fq 'oldInflight = {}' "$SPLIT_SPEC"
grep -Fq 'checkpointImage = Prefix(appHistory, checkpointFrontier)' "$SPLIT_SPEC"
grep -Fq 'roleInstance = [r \in RoleNames |-> 2]' "$SPLIT_SPEC"
grep -Fq 'checkpointConsumed =>' "$SPLIT_SPEC"
grep -Fq 'invalidRestoreRejected =>' "$SPLIT_SPEC"
grep -Fq 'AlphaV1(checkpointConcrete) = AlphaV2(restoreConcrete)' "$SPLIT_SPEC"
grep -Fq 'adapterDigest = "adapter_v1_to_v2"' "$SPLIT_SPEC"
grep -Fq 'adapterSigned' "$SPLIT_SPEC"
grep -Fq 'restoreMapsMutated = {}' "$SPLIT_SPEC"
grep -Fq 'conversionGrantState = "staged"' "$SPLIT_SPEC"
grep -Fq 'graphEpoch = conversionEpoch' "$SPLIT_SPEC"
grep -Fq 'conversionReaderConcrete = conversionWriterConcrete' "$SPLIT_SPEC"
if grep -Eq '(^|[^A-Za-z0-9_])(WF_|SF_)' "$SPLIT_SPEC"; then
    echo "fairness operator found in provider-split safety-only model" >&2
    exit 1
fi

for mutant in ProviderSplitMutantPartialPublish \
              ProviderSplitMutantOpenReadLag \
              ProviderSplitMutantLostDelta \
              ProviderSplitMutantDuplicateReplay \
              ProviderSplitMutantReaderAppend \
              ProviderSplitMutantWriterRead \
              ProviderSplitMutantMixedEpoch \
              ProviderSplitMutantWrongPredecessor \
              ProviderSplitMutantWriterReplay \
              ProviderSplitMutantRetireBeforeDrain \
              ProviderSplitMutantCheckpointBeforeDrain \
              ProviderSplitMutantSealUnequal \
              ProviderSplitMutantReopenCheckpoint \
              ProviderSplitMutantCheckpointRoleLive \
              ProviderSplitMutantRestoreOneRole \
              ProviderSplitMutantReuseCheckpoint \
              ProviderSplitMutantResurrectE4 \
              ProviderSplitMutantPublishUnvalidatedRestore \
              ProviderSplitMutantAcceptCorruptRestore \
              ProviderSplitMutantReuseRoleInstances \
              ProviderSplitMutantWrongAdapterDigest \
              ProviderSplitMutantUnsignedAdapter \
              ProviderSplitMutantWrongTargetSchema \
              ProviderSplitMutantRestoreAuthorityAmplification; do
    test -s "$ROOT/$mutant.cfg"
done
test -s "$ROOT/ProviderSplitSuccessWitness.cfg"
test -s "$ROOT/ProviderSplitRecoveryWitness.cfg"
test -s "$ROOT/ProviderSplitConversionWitness.cfg"
test -s "$ROOT/ProviderSplitCheckpointWitness.cfg"
test -s "$ROOT/ProviderSplitRejectedRestoreWitness.cfg"
test -s "$ROOT/ProviderSplitTransitionRejectWitness.cfg"

echo "STATIC_CHECK_PASS files, configured invariants, and required actions present"
echo "STATIC_CHECK_LIMITATION no TLA+ parsing or state-space exploration performed"
