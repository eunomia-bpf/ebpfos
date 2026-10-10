# An installed tool lacked the required checkpoint feature

Finding a program and accepting its help-command exit status do not prove that the requested subcommand or runtime feature exists.

## What happened

The 2026-06-15 [Podman/CRIU audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w3-podman-criu-capability-audit-implementation.md) found Podman 4.9.3 but no listed checkpoint command and no CRIU. Its help call returned success. The audit reported failure and forced reruns even when a prior failure left capability.jsonl. Raw `results/workloads/runs/20260615T-w3-podman-criu-capability-audit-v1/w3-podman-criu-capability/`. It did not claim a guest restore.

The [2026-07-28 Build Action repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-build-action-rq2-bpftool-provenance-repair.md) found a related feature mismatch: the system bpftool predated BPF_CGROUP_NAMEI_EXT and returned an empty attachment tree despite the runner attaching successfully. Building the actual feature-aware tool repaired observation support; a fresh paired KVM run was still required. Raw `results/experiments/build-action-rq2-preflight/20260729T021705Z-build-action-rq2-preflight-v1/`. This is not evidence that an empty external report proves no attachment.

The [same capability audit](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-15-w3-podman-criu-capability-audit-implementation.md) explicitly tested the repeat invocation: its first failing run wrote capability.jsonl, and the second still returned nonzero and rewrote the failure summary. A FORCE prerequisite prevented the saved output from satisfying Make freshness. This is evidence for a failed-output caching hazard and the tested repair, not evidence that a false-success rerun actually occurred before repair. Atomic success-only target publication is another option when caching is useful; unconditional rerun is simpler for a cheap capability check but repeats work.

## Root cause

The available executable and successful generic help were weaker evidence than the required feature. A saved failure output could also be mistaken for a completed Make target.

## Options and trade-offs

A feature-specific preflight cheaply localizes missing infrastructure. Installing/building the actual feature takes environment effort; replaying a saved state is a different experiment. Preserve failure without making it a cache hit. Neither host presence nor a preflight proves Linux restoration, stock admission or product speed.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual operation scope. The original restore remained blocked at this report; its retired lane is not an open dependency of today’s compiler.

During this collection’s 2026-10-10 documentation work, invoking `python` returned `/bin/bash: python: command not found`; `python3` ran the same orchestration script. This is a current workspace tool fact, not evidence about an era experiment. Use the available interpreter explicitly.

## Notice it early

Try the actual required operation or inspect its explicit capability before a long run. Ensure failure artifacts cannot satisfy build freshness.
