# Resume failed after publication had already committed

An error during gate reopening does not undo a successfully published version. Reporting overall success hides blocked calls; reporting the old version would contradict the active binding and can lead cleanup to retire live candidate resources.

## What happened

On 2026-10-02 [153bc4ac](https://github.com/eunomia-bpf/ebpfos/commit/153bc4ac) changed the replacement runtime to propagate resume errors while retaining the committed publication in its registry. Its [contemporaneous STATUS](https://github.com/eunomia-bpf/ebpfos/blob/153bc4ac/runtime/STATUS.md) reports seven real four-vCPU KVM tests passing with a simulated failed resume; raw `results/kvm-test-20261002T020030Z/` and `results/r-resume-error-20261002/make-kvm-test.log`. [The archived runtime README](../history/runtime-before-end-state/README.md) says a published package remains live, candidate cleanup is not called, and gate recovery retries resume or closes the owning control FD. This is historical native-route/control-runtime evidence, not completed all-eBPF switching.

## Root cause

The old finalization ignored `ops.resume`'s result. Publication and reopening have different commit points; one integer success/failure result cannot justify assuming every stage rolled back.

## Options and trade-offs

Ignoring resume failure makes the control result convenient but conceals liveness failure. Rolling back a committed version implicitly risks destroying live state or completed work. Reporting the reopening error while retaining the actual committed epoch costs explicit transaction state and recovery logic. Candidate cleanup must apply only before publication, and recovery must act on the owned gate. This preserves Linux-visible work and fits current compiled switching/retirement; it changes no stock-verifier rule. Recovery latency needs measurement independently of ordinary dispatch cost.

## Decision and rule location

The historical runtime retained the new registry epoch and surfaced resume failure. [Design switching, retirement and rollback](../design.md) owns the current safety obligation; [AGENTS.md](../../AGENTS.md) owns honest failures. No native takeover API is restored.

## Notice it early

Inject an error immediately after the publication commit. Read the actual active epoch, preserve live candidate resources, observe blocked callers, and exercise scoped gate recovery before attempting another replacement.
