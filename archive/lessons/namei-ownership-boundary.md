# Path selection was not implementation ownership

Choosing a registered path through verified policy does not replace the filesystem implementation or transfer ownership of its live state.

## What happened

The project began at [4918f885](https://github.com/eunomia-bpf/ebpfos/commit/4918f885), 2026-06-12. [The phase history](../history/2026-06-to-09-phases.md) records KVM path-view execution and seven reviewed workflows before the 2026-08-14 pivot (`1e9d979`, `cc08ab0`). The [historical design at d8a39e53](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/design.md) explicitly assigns selection to BPF while VFS retains object validation and lower-filesystem semantics. [Abandoned paths](../history/2026-10-01-abandoned-paths.md) retires the hook/paper as the component route.

The [July 1 workload extension](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-01-official-workload-reproduction-extension.md) made this boundary concrete: AgentFS lifecycle tests supplied useful workspace inputs, while full pjdfstest ran 238 files and 8,798 tests with 75 failed files. Its create/write/chown/mknod/truncate failures were outside the narrow path hook’s ownership and therefore could not establish that the hook replaced the filesystem or was superior. The same report kept direct POSIX metadata generators from DeltaFS/IndexFS separate from their unreproduced distributed services. Raw: `results/reproduction/2026-07-01-official-workloads/agentfs-pjdfstest/summary.json`, `deltafs-posix-mpirank-workloads/summary.json` and `indexfs-workload-extension/summary.json`. Successful workload-shape reuse did not transfer responsibility for those source systems’ broader state and methods.

The July 30 [mechanism-story revision](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-30-paper-mechanism-story-revision.md) corrected differentiation from FUSE-BPF: root_dir/no_daemon can provide passthrough without a userspace daemon, so daemon presence is not the ownership boundary. The comparison instead identified mounted filesystem, FUSE inode and forwarding responsibilities. This is the historical source-grounded reviewer correction, not a new universal literature survey. Reduced runtime process count alone does not transfer filesystem methods or live state.

## Root cause

Inference: successful pathname-view workloads could motivate a broader replacement story without supplying its ownership and compilation obligations. The old design itself stated the narrower boundary honestly.

## Options and trade-offs

A VFS selection hook preserves lower Linux behavior and cheaply supports selected workflows, with hot-path dispatch cost. Filesystem ownership mechanisms cover broader semantics at greater implementation and forwarding cost. Automatic compiled components require complete methods, data/effects and switching proof, much more effort but the actual P1/P2/P5 goal. Old workload oracles remain useful; the hook is no longer product architecture.

## Decision and rule location

[Design End state](../../docs/design.md) specifies compiled replaceable kernel code; [phase history](../history/2026-06-to-09-phases.md) preserves the earlier result’s limits.

## Notice it early

Ask which implementation and state actually changed, not just which name or callback was selected. Keep application view success separate from component replacement.

## Related lessons

[live object ownership](live-object-ownership.md), [substitution hooks](substitution-hooks.md), [whole image course correction](whole-image-course-correction.md).
