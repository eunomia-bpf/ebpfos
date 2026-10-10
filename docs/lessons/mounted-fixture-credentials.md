# Mounted test inputs were unreadable by the container user

A file readable by its host creator may be unreadable inside a container running as another user. That can prevent the reference command or service setup before the workload’s correctness oracle runs.

## What happened

The July 1 [pipeline suite](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-terminal-bench-file-service-pipeline-suite-reproduction.md) found `shell-deobfuscation` solution.sh mode 0700 unreadable by the agent: 0/3 checks. An isolated permission-adapted task copy passed 3/3 and remained explicitly adapted. The July 2 [OpenHands backend run](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-02-openhands-docker-workspace-reproduction.md) found host input mode 0600 unreadable by container uid 10001; final v4 used 0644 inputs and a writable mount, then passed file/API/pause/resume/cleanup checks. Raw roots: `results/reproduction/2026-07-01-official-workloads/terminal-bench-shell-deobfuscation-permission-adapted-oracle/` and `results/reproduction/2026-07-02-official-workloads/openhands-docker-workspace/`, including v2 permission failure and v4 logs.

The July 28 [service V2 implementation review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-implementation-review.md) also found a mode-0700 runtime parent inaccessible to nginx’s default worker and changed the intended traversal access. This was a source-review defect. The later guest timeout was not proved to be a permission failure: [the result review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-result-review.md) identifies a disabled proc interface and missing first-error evidence. A permission repair must not become an unsupported explanation for every subsequent readiness failure.

The same [July 28 V2 review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-service-config-rotation-v2-implementation-review.md) also found that static GET success did not prove worker access to temporary files. The proposed repair used a 64 KiB proxied request with `client_body_in_file_only on` and required the retained file’s size and the actual default worker UID. The root changed to mode 0711. This is a reviewed credential/access oracle, not a reported successful V2 KVM result: the review subsequently caught the probe running before worker spawn, as recorded separately in [worker probe ordering](worker-probe-before-worker-start.md). A root-readable fixture or healthy endpoint cannot replace access through the intended user.

## Root cause

Fixture ownership/mode did not grant the actual container process the intended access. The reports directly identify the inaccessible paths and modes; these are different from an implementation wrongly granting access to a genuinely protected file.

## Options and trade-offs

Giving declared test inputs the intended user/group access preserves the intended task at small setup effort. Matching fixture ownership to the container user can avoid broad public readability. Isolated adapted copies preserve the original failure, whereas blanket permission changes can damage real security semantics or shared files. Current compiled Linux permissions must match native Linux, independently of stock admission; a setup permission repair establishes no runtime speed result.

## Decision and rule location

Both recorded fixtures were repaired within declared adapted/backend scope. [AGENTS.md Git workflow and Execution evidence](../../AGENTS.md) protect shared inputs and honest adaptations; [design Measurement](../design.md) owns actual credentials and source oracles.

## Notice it early

Read the fixture through the same uid, groups and mount as the workload. Separate setup-input permissions from permission assertions that are themselves the behavior under test.
