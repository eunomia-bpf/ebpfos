# The publication model excluded new operations after rollback

A model cannot establish post-rollback service if its transition guards prohibit acquiring a new operation after rollback. Completion of an older operation answers a different question.

## What happened

The September 8 [rollback model review](https://github.com/eunomia-bpf/ebpfos/blob/c8172ea1/results/rollback-continuity-model-20260908/review.md) records the old guard excluding rolled_back. A new history witness exhausted 226 states without reaching its goal; after the guard repair its trace rolled back at state 4, acquired at 5 and completed at 6 on the source instance/epoch. All 13 TLC configurations ran, including nine removed-premise controls and three witnesses; the positive check exhausted 853 states. Review also corrected an old witness label: its actual completion preceded BeginPublication. Raw results/rollback-continuity-model-20260908/ includes before.log and [the matrix](https://github.com/eunomia-bpf/ebpfos/blob/c8172ea1/results/rollback-continuity-model-20260908/matrix.md). Witness exit 12 was expected counterexample search, not a failed safety check. No KVM or unbounded theorem was claimed.

The model survived until [October 1 deletion d46a0ee6](https://github.com/eunomia-bpf/ebpfos/commit/d46a0ee6). Its whole formal README specifies the repaired `postRollbackCalls` history: fresh work completes on source instance 1 and the source epoch, with failed candidate identities closed. TLC 2.19 checked three roles, two calls, two epochs and two operations, generating 1,556 states and exhausting 853 distinct states with an empty queue. These details delimit the same bounded run above, rather than a second execution. [Whole retained formal README](https://github.com/eunomia-bpf/ebpfos/blob/d0e2cb92930e5fc6aa5932ef43275afa9f5ab17a/formal/README.md#rollback-continuity-correction-2026-09-08).

## Root cause

The model’s operation-acquisition guard omitted the reopened-source state, and a reused witness’s label described ordering absent from its trace. The review directly establishes both scope errors.

## Options and trade-offs

Allowing the actual reopened-state acquisition repairs the model at small transition effort while preserving source-instance/epoch requirements. Reusing the older completion witness is cheaper but does not exercise a newly acquired operation. Reachability and exhaustive finite safety checks help diagnose protocol mistakes; liveness, general composition and correspondence to compiled Linux need additional proof and execution work. Stock verification and timing are separate; TLC state counts are not runtime performance.

Permitting acquisition in every phase would hide the missing transition while violating exclusion during drain/publication. Only the restored-source phase should reopen. Recording acquisition after rollback adds model state and review effort, without establishing fairness or eventual scheduling. A faithful compiled runtime must implement that admission/wait behavior under unchanged stock verification. Restoring the retired signed admission route is not required by today's design; the state counts supply no performance comparison. [Whole retained formal README](https://github.com/eunomia-bpf/ebpfos/blob/d0e2cb92930e5fc6aa5932ef43275afa9f5ab17a/formal/README.md#rollback-continuity-correction-2026-09-08).

## Decision and rule location

The missing model path and label were repaired. [Design P5/P7 and Measurement](../../docs/design.md) owns replacement and independent progress; [CONTRIBUTING.md](../../CONTRIBUTING.md) forbids promoting bounded checks to proofs. General composition, liveness and real compiled continuity remain open.

The old formal/admission implementation was removed on October 1. [Design Safety](../../docs/design.md) owns source restoration and safe switching now; [Implementation Current phase](../history/2026-10-25-implementation-before-organization.md) places closure-complete stock admission before expanded formal work. [Switching proof scope](switching-proof-scope.md) keeps finite checks separate from the desired general proof. [Whole retained formal README](https://github.com/eunomia-bpf/ebpfos/blob/d0e2cb92930e5fc6aa5932ef43275afa9f5ab17a/formal/README.md#rollback-continuity-correction-2026-09-08).

## Notice it early

Build a witness that orders rollback, new acquire and complete explicitly. Inspect the trace and action coverage, rather than inferring the transition from an earlier witness’s name.

## Runtime recurrence: selector restoration can itself refuse (2026-10-17)

The [RT process-view recovery run](../archive/experiments/pp-process-versions/selector-recovery-analysis.md) exercises the same acquisition boundary with real Linux syscalls. Lowering soft RLIMIT_NOFILE while an update callback refuses causes the subsequent dup3 restoration to fail with EBADF. The old owner closes its saved view anyway and releases serialization: eight new constructors per separate native/compiled KVM guest capture the rejected version and execute both of its methods. Calling the update a rollback did not establish restored-source acquisition.

The repaired owner retains the saved descriptor and both callback/restore errors, refuses constructors and further preparations with EOWNERDEAD, and retries restoration under the same mutex. Each fixed guest passes eight failed retries without losing its backup, eight successful recoveries after the caller repairs the limit, and sixteen idempotent recovery checks. Existing bound methods work while pending; fresh constructors bind the old methods only after actual restoration. This bounded runtime evidence complements rather than replaces the historical finite-model scope. The source owner grows48→64 bytes and requires rebuilding clients; no live-owner migration or general lifetime proof is claimed. Recovery restores selector/flags, not arbitrary callback effects. The existing safety invariant in CONTRIBUTING.md remains the rule location.
