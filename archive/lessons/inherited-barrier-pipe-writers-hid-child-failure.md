# Inherited pipe ends prevented a barrier from seeing child failure

A parent waiting for a child’s ready byte can block after that child exits if another process retains an unused write end of the pipe. Pipe EOF depends on every writer, not just the intended sender.

## What happened

The July 29 [toolchain implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-toolchain-environment-implementation.md) records a preflight-blocker review repairing unused barrier pipe ends in concurrent children. A child failing before readiness could otherwise leave the parent waiting until the KVM timeout. The later preflight results/experiments/toolchain-environment-preflight/20260729T171312Z-toolchain01/ and three-boot formal run passed the paired-start protocol. The review identified a control-flow hazard; it does not report an actual earlier timed-out guest due to this pipe leak.

## Root cause

The forked descriptor ownership did not match the barrier’s expected producer set, so process exit did not imply end-of-stream.

## Options and trade-offs

Close each unused pipe end immediately in parent and children, with small lifecycle effort and faithful Linux pipe semantics. Bounded waits remain useful diagnostics but do not fix hidden EOF. A different barrier can work with its own cancellation/ownership protocol. A paired release is not measured execution overlap; that needs interval evidence. This orchestration repair changes no verifier rule and supplies no product speed or general replacement result.

## Decision and rule location

The historical controller closed unused ends. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own actual synchronization and bounded concurrency claims.

## Notice it early

Make one child fail before signaling ready. Verify the parent sees EOF or the specific error promptly, and list every process retaining a writer.

## A native observer also kept a writer alive

The later [pipe growth/restore prototype](../../experiments/proto/archive/process-versions/pipe-growth-restore/analysis.md)
records an actual timeout with the same hidden-writer lifetime problem.
`results/px1-pipe-growth-restore-20261010b/` built successfully, then reached
the 120-second KVM deadline without a case record or guest exit. The observer
kept an `fget` reference to the writer file until `FINISH`, while the client
called `FINISH` only after closing its descriptor and draining to EOF.
That retained file reference prevented final writer release. The blocked
stage is source-derived; the failed console supplies no snapshot counters.

The corrected observer releases its writer reference immediately after the
worker has actually joined. Its reader reference still permits later
snapshots without keeping the write end open. The unchanged client then
passes all 36 cases and observes 36 EOFs in the third run. The original
module/client, actual timeout exception and both consoles remain compressed,
with failure and case data in the adjacent 41-record CSV.

An observation reference can change the event being observed. Keep a writer
reference through an entered write when its lifetime requires it, then release
it before using EOF to establish final writer release. A numeric close call
alone is insufficient. This private probe repair changes no native pipe
fields and supplies no compiled switching or retirement proof.
