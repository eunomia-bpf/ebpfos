# Inherited pipe ends prevented a barrier from seeing child failure

A parent waiting for a child’s ready byte can block after that child exits if another process retains an unused write end of the pipe. Pipe EOF depends on every writer, not just the intended sender.

## What happened

The July 29 [toolchain implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-29-toolchain-environment-implementation.md) records a preflight-blocker review repairing unused barrier pipe ends in concurrent children. A child failing before readiness could otherwise leave the parent waiting until the KVM timeout. The later preflight results/experiments/toolchain-environment-preflight/20260729T171312Z-toolchain01/ and three-boot formal run passed the paired-start protocol. The review identified a control-flow hazard; it does not report an actual earlier timed-out guest due to this pipe leak.

## Root cause

The forked descriptor ownership did not match the barrier’s expected producer set, so process exit did not imply end-of-stream.

## Options and trade-offs

Close each unused pipe end immediately in parent and children, with small lifecycle effort and faithful Linux pipe semantics. Bounded waits remain useful diagnostics but do not fix hidden EOF. A different barrier can work with its own cancellation/ownership protocol. A paired release is not measured execution overlap; that needs interval evidence. This orchestration repair changes no verifier rule and supplies no product speed or general replacement result.

## Decision and rule location

The historical controller closed unused ends. [AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../design.md) own actual synchronization and bounded concurrency claims.

## Notice it early

Make one child fail before signaling ready. Verify the parent sees EOF or the specific error promptly, and list every process retaining a writer.
