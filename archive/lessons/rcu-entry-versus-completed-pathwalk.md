# RCU entry was mistaken for an entirely RCU-mode open

A path operation can enter from RCU-walk, legitimize its borrowed path in place and finish without a full restart. That success does not mean the entire operation stayed in RCU-walk.

## What happened

The July 30 [mechanism-story review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-paper-mechanism-story-revision.md) corrected the RESOLVE_CACHED description: selection entered from RCU-walk and completed after in-place legitimization without a full restart. It withdrew the stronger whole-operation RCU-mode claim. The report reused existing selected-target KVM evidence and introduced no new measurement. The July 31 [lifetime review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-31-rq3-concurrent-target-lifetime-implementation-review.md) separately required actual successful return events when attributing concurrent RCU target resolution.

## Root cause

The paper collapsed entry mode, reference acquisition, restart behavior and completion into one label; the review explicitly distinguishes them.

## Options and trade-offs

An entry-branch observation is cheap and establishes entry mode. Observing legitimization and restart paths adds instrumentation effort and supports a more precise construction claim. Forcing the entire operation to remain in RCU mode would require a different lifetime/completion design, potentially rejecting legitimate Linux operations. Preserving normal VFS completion best matches Linux fidelity; stock admission of the compiled code remains separate. Absence of a full restart supplies no end-to-end performance bound.

## Decision and rule location

The historical paper wording was corrected and selected-target mechanism retired. [Design P4/P5 and Measurement](../../docs/design.md) owns faithful source contexts and limited evidence; [AGENTS.md Safety invariant](../../AGENTS.md) forbids overstating bounded checks.

## Notice it early

Trace entry mode, legitimization, restart and final return separately. State exactly which transition the evidence observed.
