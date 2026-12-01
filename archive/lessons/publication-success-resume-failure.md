# Resume failed after publication had already committed

An error during gate reopening does not undo a successfully published version. Reporting overall success hides blocked calls; reporting the old version would contradict the active binding and can lead cleanup to retire live candidate resources.

## What happened

On 2026-10-02 [153bc4ac](https://github.com/eunomia-bpf/ebpfos/commit/153bc4ac) changed the replacement runtime to propagate resume errors while retaining the committed publication in its registry. Its [contemporaneous STATUS](https://github.com/eunomia-bpf/ebpfos/blob/153bc4ac/runtime/STATUS.md) reports seven real four-vCPU KVM tests passing with a simulated failed resume; raw `results/kvm-test-20261002T020030Z/` and `results/r-resume-error-20261002/make-kvm-test.log`. [The archived runtime README](../history/runtime-before-end-state/README.md) says a published package remains live, candidate cleanup is not called, and gate recovery retries resume or closes the owning control FD. This is historical native-route/control-runtime evidence, not completed all-eBPF switching.

The 19:58 UTC [aca204b0 cleanup extension](https://github.com/eunomia-bpf/ebpfos/commit/aca204b0f5f09051c18ddca5b08516150e58a30a) made the distinction explicit with a `published` flag. Candidate cleanup runs only before publication, even when resume changes the returned result to failure. Its control asserts EIO and a closed gate while the registry still holds epoch one and the candidate remains fully prepared; the abort count is unchanged. The [complete status](https://github.com/eunomia-bpf/ebpfos/blob/aca204b0f5f09051c18ddca5b08516150e58a30a/runtime/STATUS.md) records the nine-test four-vCPU suite under kernel `29dd1b55b` and Ubuntu Clang 18.1.3, raw `results/kvm-test-20261002T195703Z/`. Resume failure is deliberately simulated in the transaction callback; this is not evidence of a naturally occurring kernel reopening failure or of actual live-candidate reclamation.

## Root cause

The old finalization ignored `ops.resume`'s result. Publication and reopening have different commit points; one integer success/failure result cannot justify assuming every stage rolled back.

## Options and trade-offs

Ignoring resume failure makes the control result convenient but conceals liveness failure. Rolling back a committed version implicitly risks destroying live state or completed work. Reporting the reopening error while retaining the actual committed epoch costs explicit transaction state and recovery logic. Candidate cleanup must apply only before publication, and recovery must act on the owned gate. Tracking publication independently of the final return code costs little state and protects that distinction when adding cleanup hooks; treating every error as a pre-publication abort cannot do so. [Explicit state and control](https://github.com/eunomia-bpf/ebpfos/commit/aca204b0f5f09051c18ddca5b08516150e58a30a). This preserves Linux-visible work and fits current compiled switching/retirement; it changes no stock-verifier rule. Recovery latency needs measurement independently of ordinary dispatch cost.

## Decision and rule location

The historical runtime retained the new registry epoch and surfaced resume failure. [Design switching, retirement and rollback](../../docs/design.md) owns the current safety obligation; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest failures. No native takeover API is restored.

## Notice it early

Inject an error immediately after the publication commit. Read the actual active epoch, preserve live candidate resources, observe blocked callers, and exercise scoped gate recovery before attempting another replacement.
