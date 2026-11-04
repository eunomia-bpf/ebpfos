# Most lookup cost remained before the BPF decision

Reducing program invocations does not remove the dispatch work done to decide whether a program should run. Optimizing the BPF body can miss the dominant cost of negative scope checks.

## What happened

The [July 27 attribution](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-fxmark-bpf-invocation-attribution.md) counted about ten runs per FxMark operation and roughly 24 ns per BPF body. Exact-parent registration reduced runs to one, yet the [empty-scope diagnostic](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-fxmark-exact-empty-dispatch-diagnostic.md) counted zero program runs while its normal two-second preflight reached only 1.251M operations/s against unattached 2.424M. Raw: `results/experiments/fxmark-rq2-preflight/20260727T-exact-empty-run-count-v2/` and `20260727T-exact-empty-preflight-v1/` under the same parent root. The [global-parent implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-27-namei-ext-global-parent-fast-path-implementation.md) moved a conservative parent filter before the slow wrapper; its normal preflight reached 2.403M exact-empty operations/s. All are scoped diagnostics, not general cost constants.

## Root cause

Every pathname component still entered the wrapper, built contexts and discovered cgroup ownership before rejecting a nonmatching scope. This is the diagnostic report’s attribution, bounded by its one-cell experiment.

## Options and trade-offs

A conservative RCU parent registry can reject irrelevant components early, adding publication and lifetime complexity; false positives cost work, false negatives skip required behavior. A path-walk snapshot adds state across mount/symlink transitions and can enlarge the inactive path. A dentry bit loses mount identity without extra state. Caching decisions or invoking only on cache misses changes update visibility unless an explicit coherence protocol preserves Linux behavior. Stock verifier admission checks the program, not all native dispatch semantics; no diagnostic ratio proves today’s compiled runtime speed.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) requires actual observations and rejects unnecessary gates; [design Performance and Measurement](../../docs/design.md) owns same-source native comparison. The retired VFS hook is not today’s component architecture or stock compilation evidence.

## Notice it early

Use an attached condition that executes no program to separate dispatch from program-body cost. Count invocation units independently of visible operations and inspect where negative filtering occurs.
