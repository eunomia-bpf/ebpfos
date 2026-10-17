# Closing a socket descriptor does not destroy an aliased receive queue

A descriptor identifies one owner of a socket file, not the socket's entire
lifetime. Releasing the original descriptor can leave an alias and every
file reachable from the socket's queued messages alive.

## What happened

On 2026-10-10 [4e9eb239](https://github.com/eunomia-bpf/ebpfos/commit/4e9eb239),
the [socket-alias prototype](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/README.md)
and [36-case CSV](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/measurements.csv)
ran in real KVM Linux. Each Unix datagram receiver had two descriptors and
one queued message containing two distinct reader files. Source reader
descriptors and sender closed before either receiver descriptor closed.

Closing either receiver descriptor first left both queued readers present
through a 30 ms hold. The remaining descriptor could recover both original
layouts and checked payloads. Consuming without ancillary space or closing
the last receiver descriptor instead released both. All 72 objects were
eventually freed with clean release snapshots.

Raw is `results/px1-scm-rights-socket-alias-20261010a/`; the
[analysis](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/analysis.md) records
four-vCPU/512-MiB KVM Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC/G++ 13.3.0/GNU ld 2.42 and QEMU 8.2.2. Twelve full receives install
24 readers and compare 768 payload bytes. EBADF for the closed socket
descriptor is checked before receive could reuse its number. All rows are
intact; no console repair is needed. Reader presence records final release,
not numeric references, and repeated module totals are not summed.

## Root cause

`f_dupfd` in `kernel/fs/file.c` installs another
reference to the same file. The socket release path in `kernel/net/socket.c`
and queue destruction in `unix_release_sock` run when that socket file's
lifetime ends, not on every descriptor close. Keep the socket's queued file
owners in the component ledger while any socket-file owner survives.
Inference: attaching all queued effects to the descriptor that first reached
the socket would replace file lifetime with one handle's lifetime. [Actual
release paths and close-order matrix](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/analysis.md).

## Options and trade-offs

Descriptor-only accounting is simpler but discards Linux's aliased file and
queued owners. Tracking socket-file references and queued ownership edges
requires more compiler/runtime effect analysis and preserves original dispatch
until actual release. Keeping old code forever avoids premature reclamation
but prevents retirement; any-one-close reclamation is too early. Stock
verification does not establish those source lifetime facts. This fits
[design component ownership, views and switching](../design.md), with no
measured eBPF or replacement performance. The 30 ms hold and native syscall
intervals are diagnostic coordination costs. [Timing/scope](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/analysis.md).

## Decision and rule location

Keep the socket file and queued files as distinct owner relationships under
[design Components, data and versions](../design.md). The native prototype
implements no compiled ledger or replacement protocol. [AGENTS.md](../../AGENTS.md)
owns source fidelity and actual execution evidence; full compiled drainage
remains open.

## Notice it early

Close original and duplicate in both orders, confirm the disposed descriptor
is invalid before reuse, then test full receive, truncation or final close
through the survivor. Inspect returned methods/payloads and final release
separately from allocation freeing. Mark omitted receive/poll cells as absent
operations rather than observed zero-time or empty-queue results.
[Complete case cells](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/measurements.csv).

This bounded native diagnostic executes no eBPF or replacement; writers and
control also retain native module code. It does not cover concurrent aliases
or socket ownership cycles.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-socket-alias/analysis.md).

## Related lessons

[Queued file owners](px1-scm-rights-queued-file.md),
[shutdown retains the queue](px1-scm-rights-read-shutdown.md),
[descriptor rebind and in-flight file](px1-pipe-inflight-fd-rebind.md).
