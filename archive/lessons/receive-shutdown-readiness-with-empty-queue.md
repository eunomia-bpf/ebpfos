# Receive shutdown reports readability without a queued datagram

A Unix datagram socket can report `POLLIN` after read shutdown even when its
receive queue is empty and a nonblocking receive returns `EAGAIN`. Using
readability as a count of queued messages, a successful receive or an ownership
test would change Linux's observable behavior.

## What happened

On 2026-10-10 [5047b2a6](https://github.com/eunomia-bpf/ebpfos/commit/5047b2a6)'s
[read-shutdown prototype](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md)
ran 36 native KVM cases: two send orders, shutdown/control, three disposal
actions and three repeats. Raw is
`results/px1-scm-rights-read-shutdown-20261010a/`; the
[36-row extract](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/measurements.csv)
retains poll flags and actual receive outcomes.

All 24 receiving cases consumed the tagged datagram, whether they returned
both files or truncated ancillary delivery. Their next nonblocking receive
returned EAGAIN. The twelve shutdown receiving cases still reported POLLIN;
the twelve unchanged cases reported no events. The twelve socket-close cases
did not perform these later operations: their placeholder cells are not
empty-queue readiness observations. [Case matrix and omitted-field semantics](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

The existing guest was four-vCPU/512-MiB KVM Linux
`7.1.8-00269-gb809cfaaf37b-dirty` #63, GCC/G++ 13.3.0/GNU ld 2.42,
QEMU 8.2.2. No eBPF, stock load or replacement ran. One input-device console
message split a row; the extractor joins only its original fragments in a
parsing view, retaining complete compressed console bytes. [Identity and
extraction evidence](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

## Root cause

`unix_dgram_poll` reports the receive-shutdown state independently of queued
messages. The nonblocking empty-datagram path returns EAGAIN; this receive
path's explicit nonblocking EOF conversion applies to sequence-packet sockets,
not this datagram setup. `unix_shutdown` changes state and wakes waiters
without purging the queue. Inference: collapsing readiness, queue contents
and receive result into one predicate loses these separate source states.
[Source explanation](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md),
[Unix socket source](../../kernel/net/unix/af_unix.c),
[datagram receive source](../../kernel/net/core/datagram.c).

## Options and trade-offs

Interpreting POLLIN as data availability simplifies dispatch but changes the
measured Linux result. Preserving the source poll predicate and then handling
the actual receive status costs runtime/continuation work and retains both
shutdown and queue state. Busy retrying on readiness risks wasted work; this
control does not measure blocking waits or select a scheduling policy.
Stock memory admission cannot establish receive-result equivalence. Compiling
the real poll/receive paths fits [design P3/P4/P5/P7](../../docs/design.md), at greater
compiler/effect-analysis effort than a queue-only shortcut. No performance,
compiled-socket admission or switching result follows from native syscall
intervals. [Measured scope](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

## Decision and rule location

Keep readiness, queued owners and receive status separate under [design
faithful source semantics and waits](../design.md). The prototype chooses no
new product API or verifier policy. [CONTRIBUTING.md](../../CONTRIBUTING.md) requires
faithful Linux behavior and actual execution evidence; compiled socket/wait
closure remains open in [implementation.md](../../docs/implementation.md).

## Notice it early

Poll before and after consumption, then perform a real nonblocking receive.
Include shutdown and unchanged controls, full/truncated ancillary delivery
and omitted-operation rows. Do not infer EOF, a remaining message or a
reference count from a readiness flag. Blocking receive, incoming concurrent
sends and other socket types need their own evidence. [Saved poll/receive
cells](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/measurements.csv).

## Related lessons

[Shutdown retains queued owners](scm-rights-lifetimes.md#px1-scm-rights-read-shutdown),
[timer readiness after removal](timer-lifetime-and-deadlines.md#px1-posix-timer-pending-invalidation),
[implicit epoll interests](epoll-implicit-error-interest.md).
