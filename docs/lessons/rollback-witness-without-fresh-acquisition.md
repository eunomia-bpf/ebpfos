# The rollback witness completed an old call but could not start a new one

A rollback test can reopen admission and complete a call acquired earlier while still refusing every fresh operation. Such a witness establishes neither restored service nor eventual progress. [Whole historical model record](https://github.com/eunomia-bpf/ebpfos/blob/d0e2cb92930e5fc6aa5932ef43275afa9f5ab17a/formal/README.md#rollback-continuity-correction-2026-09-08).

## What happened

The September 8 correction in the model retained until [October 1 deletion d46a0ee6](https://github.com/eunomia-bpf/ebpfos/commit/d46a0ee6) found that Acquire allowed only staged/committed phases although rollback reopened the gate. The old witness merely completed a pre-acquired call. The repaired guard also admitted the rolled-back phase; a new `postRollbackCalls` history required a freshly acquired operation to complete on source instance 1 and the source epoch, with failed candidate identities closed. TLC 2.19 checked the three-role/two-call/two-epoch/two-operation model: 1,556 generated and 853 distinct states, queue empty; nine premise-removal cases and three reachability witnesses had their expected outcomes. The new witness with the old guard exhausted 226 distinct states without reaching post-rollback work. Raw: `results/rollback-continuity-model-20260908/`. This was model execution, not a KVM or compiled-runtime experiment. [Whole retained formal README](https://github.com/eunomia-bpf/ebpfos/blob/d0e2cb92930e5fc6aa5932ef43275afa9f5ab17a/formal/README.md#rollback-continuity-correction-2026-09-08).

## Root cause

The model's gate state and phase guard disagreed after rollback. Inference: the existing witness obscured the disagreement because completing a token acquired before the failure did not exercise Acquire again. An enabled completion action did not imply enabled fresh admission. [Whole retained formal README](https://github.com/eunomia-bpf/ebpfos/blob/d0e2cb92930e5fc6aa5932ef43275afa9f5ab17a/formal/README.md#rollback-continuity-correction-2026-09-08).

## Options and trade-offs

A pre-acquired-call witness is easy to reach and verifies old-call completion, but omits fresh service. Recording acquisition after the rollback transition and requiring its completion adds model state and effort while exposing the missing phase guard. Permitting acquisition in every phase would hide the defect by violating drain/publication exclusion; only the source-restored phase should reopen. Reachability still proves no fairness or eventual execution. A faithful compiled switching runtime needs the corresponding real admission/wait semantics under stock verification, with no resurrection of the old signed admission route. No performance result follows from the finite model. [Whole retained formal README](https://github.com/eunomia-bpf/ebpfos/blob/d0e2cb92930e5fc6aa5932ef43275afa9f5ab17a/formal/README.md#rollback-continuity-correction-2026-09-08).

## Decision and rule location

The historical model admitted new source calls after rollback and strengthened its witness. The old formal/admission implementation was removed on October 1; [Design Safety](../design.md) owns unchanged source restoration and safe switching now, while [Implementation Current phase](../implementation.md) defers expanded formal work until core admission. The missing model transition was fixed; implementation correspondence and general switching liveness remain open. [Switching proof scope](switching-proof-scope.md) owns the distinction between finite checks and the desired proof. [Whole retained formal README](https://github.com/eunomia-bpf/ebpfos/blob/d0e2cb92930e5fc6aa5932ef43275afa9f5ab17a/formal/README.md#rollback-continuity-correction-2026-09-08).

## Notice it early

After abort, start a new operation rather than relying on a token held before abort. Track its acquisition time, source version and completed effect, and check that failed candidate identities are gone. Separate the existence of a completing trace from a claim that every admissible schedule makes progress. [Whole retained formal README](https://github.com/eunomia-bpf/ebpfos/blob/d0e2cb92930e5fc6aa5932ef43275afa9f5ab17a/formal/README.md#rollback-continuity-correction-2026-09-08).
