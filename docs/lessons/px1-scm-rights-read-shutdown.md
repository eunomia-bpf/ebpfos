# Read shutdown does not release queued file owners

Changing a socket's receive state does not destroy its queued file references.
Retiring an implementation at read shutdown would ignore original files that
remain reachable through the existing receive queue.

## What happened

On 2026-10-10 [5047b2a6](https://github.com/eunomia-bpf/ebpfos/commit/5047b2a6),
the [read-shutdown prototype](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/README.md)
and [36-case CSV](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/measurements.csv)
ran in real KVM Linux. Two readers were queued on a Unix datagram socket,
with their source descriptors and sender closed. Eighteen cases then called
`shutdown(SHUT_RD)`; eighteen left the socket unchanged.

Both readers stayed present after shutdown and through a 30 ms hold, without
any calls in flight. Receiving with ancillary space still installed both
original files and preserved their layouts and payloads. Receiving without
ancillary space or closing the socket released both queued readers. All 72
objects were eventually freed with clean release snapshots.

Raw is `results/px1-scm-rights-read-shutdown-20261010a/`; the
[analysis](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md)
records four-vCPU/512-MiB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC/G++ 13.3.0/GNU ld 2.42 and QEMU 8.2.2. Full receives compare 768 payload
bytes through the original methods. Reader presence observes final file
release, not numeric references; repeated module totals are not summed.

## Root cause

`unix_shutdown` in `kernel/net/unix/af_unix.c` changes state without purging
the receive queue. `__unix_dgram_recvmsg` can still consume existing messages;
`unix_release_sock` actually discards them. Keep queued file owners in the
component effect ledger until a receive or final socket release drops them.
Inference: treating shutdown state as a queue destructor substitutes one
source effect for a different release path. [Observed source and cleanup](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

The separate [shutdown-readiness lesson](receive-shutdown-readiness-with-empty-queue.md)
records POLLIN with an empty queue/EAGAIN. That observation cannot replace
the file-owner release observations here.

## Options and trade-offs

Treating shutdown as removal is a simpler ledger but changes Linux's ability
to receive the existing files and their lifetime. Preserving queue owners
until actual message destruction or socket release needs finer source-effect
analysis and runtime drainage. Retaining all old code indefinitely is
conservative but prevents reclamation; shutdown-only reclamation is premature.
Stock memory checking supplies none of these ownership facts. This fits
[design component ownership, switching and waits](../design.md), with more
compiler/runtime effort. The 30 ms hold and syscall intervals measure native
coordination, not replacement cost or isolated reference operations.
[Measured timing/limits](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

## Decision and rule location

Keep queued file owners until their actual releases under [design Components,
data and versions](../design.md). The native control implements no eBPF ledger
or replacement protocol. [AGENTS.md](../../AGENTS.md) owns honest execution
scope; complete compiled ownership/drain behavior remains open.

## Notice it early

Inspect reader presence after shutdown, after a hold and after full receive,
truncated receive or socket close. Verify each returned object's methods and
payload, and separate final file release from allocation freeing. Keep the
exact original console fragments when deriving rows; one observed input-device
message is removed only from a parsing view, with no expected cells supplied.
[Complete cases and extraction](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

This native diagnostic executes no eBPF or replacement. Writers and control
also pin native code, and blocking receive was not measured.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-read-shutdown/analysis.md).

## Related lessons

[Shutdown readiness](receive-shutdown-readiness-with-empty-queue.md),
[queued files](px1-scm-rights-queued-file.md),
[socket aliases](px1-scm-rights-socket-alias.md).
