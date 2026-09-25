---
name: ebpfos-milestone-delivery
description: Deliver load-bearing eBPFOS implementation milestones through batched incremental development and one authoritative KVM gate. Use for eBPFOS componentization, runtime, handoff, successor execution, rollback, application continuity, donor retirement, and related kernel or userspace implementation work.
---

# eBPFOS Milestone Delivery

Product/architecture constraints, the git workflow, and the continue-without-asking
precedence rule live in `AGENTS.md` — this skill only adds the milestone-delivery
procedure on top of them.

1. Select one load-bearing product milestone that removes a demonstrated
   blocker. Define success by executable behavior, not artifact counts or
   identity markers.
2. Use incremental artifacts and focused tests while iterating. Once a
   coherent change closes the observed blocker, commit and push it
   immediately; leave failed experiments and temporary diagnostics
   uncommitted.
3. Don't add one-shot preflights, proof-only slices, evidence-only commits,
   or a full authoritative rebuild per micro-step — keep fail-closed checks
   proportional and tied to the implementation path.
4. When the whole workload milestone is ready, run its one clean
   authoritative source-to-real-4-vCPU-KVM gate and preserve the raw output.
5. Push the kernel first only for an irreducible generic privileged/root
   substrate change; otherwise keep the step in the parent repo.
6. When an OpenCode worker should outlive the launching command, give it an
   independent process session and file-backed output with detached stdin.
   A command-session ID alone is not evidence of durable execution; when
   recovering a worker that disappeared without a completion result, reuse
   its existing session and raw event path rather than starting a new one.
