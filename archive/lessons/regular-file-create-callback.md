# A regular-file mknod reached FUSE create rather than mknod

An engagement counter can reject correct execution when it assumes a userspace operation maps to a same-named filesystem method.

## What happened

The 2026-07-27 record in [d488578a](https://github.com/eunomia-bpf/ebpfos/commit/d488578a) reports a KVM FUSE preflight with all correctness rows passing, 22 create callbacks and zero mknod callbacks. Its mknod-counter requirement alone failed. Raw: `results/experiments/agent-workspace-rq2-preflight/20260727T-agent-workspace-rq2-preflight-v2/`.

## Root cause

Linux routes `mknod(S_IFREG)` through `vfs_create`; device/FIFO/socket creation uses `vfs_mknod`. The regular-file lifecycle therefore exercised FUSE `.create`.

## Options and trade-offs

Requiring `.mknod` was simple but wrong. Following the actual Linux call path and counting `.create` preserved the workload with negligible measurement effort/cost. It changed no stock verifier rule. This historical diagnostic supports P4’s faithful oracle, not current whole-kernel compilation.

## Decision and rule location

The historical runner corrected its counter requirement. Current evidence scope lives in [CONTRIBUTING.md](../../CONTRIBUTING.md) and [design Measurement](../../docs/design.md).

## Notice it early

Trace the configured syscall-to-filesystem path before choosing the counter; distinguish operation semantics from similarly named callbacks.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [guest output attribution](interleaved-serial-records.md).
