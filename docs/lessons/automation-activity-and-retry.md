# Supervisor activity and retry timing did not track real work

A supervisor can launch competing work from stale process evidence or postpone an authorized continuation because its retry clock starts at the wrong event. Both reduce delivery without repairing a compiler failure.

## What happened

On 2026-08-16 [commit c6426a2f](https://github.com/eunomia-bpf/ebpfos/commit/c6426a2f) rejected stale AgentSight PID files; [commit 953aa79c](https://github.com/eunomia-bpf/ebpfos/commit/953aa79c) on 08-17 backed off exhausted goal workers. On 09-05 [commit 9c54d717](https://github.com/eunomia-bpf/ebpfos/commit/9c54d717) corrected the ten-minute retry interval from when an exited chain was noticed to the previous launch attempt, retaining suppression by actual active cloud/local/build/test/KVM work. [Operator continuation instructions](../user-instruction.md) document the ten-minute threshold and fallback direction. Commit subjects support the first two defects; their wider behavioral cause is inferred, not a measured service-availability result.

The [whole August 16 launcher](https://github.com/eunomia-bpf/ebpfos/blob/c6426a2f7118791d22916b10deb0ffb2c8fca69b/.devcontainer/start-agentsight.sh) makes the stale-PID mechanism concrete: the old early return required only a numeric saved PID and a successful signal-zero liveness check. The patch additionally requires a readable process command line containing agentsight and the selected monitor/bind name. Inference from the old early return: PID reuse by an unrelated live process could suppress startup of the intended service. The commit retains no actual reused PID or failed startup log, so it establishes the source hazard and repair, not an observed service outage or proof of process ownership.

## Root cause

The orchestrator mixed durable process labels, actual liveness and launch/observation timestamps. The September timing error is directly documented; the stale-PID/exhaustion interpretation follows the repair subjects.

The [August 17 service patch](https://github.com/eunomia-bpf/ebpfos/commit/953aa79c3d4842ba003ed301909ae3e31554eb67) changed RestartSec from 30 seconds to six hours while retaining Restart=always and control-group cleanup. The [whole worker script](https://github.com/eunomia-bpf/ebpfos/blob/953aa79c3d4842ba003ed301909ae3e31554eb67/.devcontainer/run-codex-goal.sh) runs the resumed task as the service's child process; the [whole service](https://github.com/eunomia-bpf/ebpfos/blob/953aa79c3d4842ba003ed301909ae3e31554eb67/.devcontainer/ebpfos-codex-goal.service) applies that fixed delay to every exit, rather than classifying exhaustion. Inference: this reduces repeated exhausted launches but also delays ordinary recoverable exits. No launch-count, resource-consumption or recovery-time measurement accompanies the change.

## Options and trade-offs

Aggressive retries reduce idle time but can duplicate active writers or spin on exhausted capacity. Activity-aware continuation and explicit retry timing cost orchestration work; real credentials/capacity constraints must remain visible. These repairs affect task scheduling, not Linux fidelity, stock verification or demonstrated product performance.

Checking a saved PID's command line is cheap and more informative than liveness alone, but substring matches and PID reuse during the check do not prove ownership of the intended process. A service manager or an exact owned process handle can track lifecycle more directly at greater integration effort. A fixed six-hour restart delay limits retries at the cost of response time; distinguishing real exhaustion from ordinary failure needs an actual exit contract. These are historical orchestration choices, not current mandatory intervals or additional compiler gates. [Launcher repair](https://github.com/eunomia-bpf/ebpfos/commit/c6426a2f7118791d22916b10deb0ffb2c8fca69b), [service repair](https://github.com/eunomia-bpf/ebpfos/commit/953aa79c3d4842ba003ed301909ae3e31554eb67).

## Decision and rule location

[AGENTS.md Precedence/Git workflow](../../AGENTS.md) owns automatic authorized work and shared-state care; [implementation](../implementation.md) is the current TODO. Historical ten-minute deployment settings are not new repository gates.

## Notice it early

Compare recorded PIDs with actual work and audit launch, exit and observation times separately. Preserve real active implementation while resuming useful work.

Exercise stale PID files with unrelated live processes and record the actual restart reason before choosing a retry delay. Separate exited, exhausted, running and merely PID-reachable states; do not infer an availability result from the configuration value. [Retained August launcher](https://github.com/eunomia-bpf/ebpfos/blob/c6426a2f7118791d22916b10deb0ffb2c8fca69b/.devcontainer/start-agentsight.sh), [service](https://github.com/eunomia-bpf/ebpfos/blob/953aa79c3d4842ba003ed301909ae3e31554eb67/.devcontainer/ebpfos-codex-goal.service).
