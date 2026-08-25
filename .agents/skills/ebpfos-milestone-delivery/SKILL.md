---
name: ebpfos-milestone-delivery
description: Deliver load-bearing eBPFOS implementation milestones through batched incremental development and one authoritative KVM gate. Use for eBPFOS componentization, runtime, handoff, successor execution, rollback, application continuity, donor retirement, and related kernel or userspace implementation work.
---

# eBPFOS Milestone Delivery

1. Select one load-bearing product milestone that removes a demonstrated
   blocker. Define success by executable behavior, not artifact counts or
   identity markers.
2. Preserve unrelated dirty work and failed evidence. Batch the milestone's
   dependent changes, using incremental artifacts and focused tests while
   iterating.
3. Do not add one-shot preflights, proof-only slices, evidence-only commits, or
   a full authoritative rebuild per micro-step. Keep fail-closed checks
   proportional and tied to the implementation path.
4. When the whole batch is ready, run one clean authoritative source-to-real-
   4-vCPU-KVM gate and preserve its raw output.
5. Commit and push validated kernel changes first. Then commit and push the
   parent gitlink, code, and evidence together.
6. Immediately continue with the next load-bearing milestone.
