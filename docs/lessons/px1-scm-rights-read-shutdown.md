# Read shutdown does not release queued file owners

The [read-shutdown prototype](../../experiments/proto/scm-rights-read-shutdown/README.md)
and [36-case CSV](../../experiments/proto/scm-rights-read-shutdown/measurements.csv)
ran in real KVM Linux. Two readers were queued on a Unix datagram socket,
with their source descriptors and sender closed. Eighteen cases then called
`shutdown(SHUT_RD)`; eighteen left the socket unchanged.

Both readers stayed present after shutdown and through a 30 ms hold, without
any calls in flight. Receiving with ancillary space still installed both
original files and preserved their layouts and payloads. Receiving without
ancillary space or closing the socket released both queued readers. All 72
objects were eventually freed with clean release snapshots.

The trap is treating read shutdown as destruction of queued effects.
`unix_shutdown` in `kernel/net/unix/af_unix.c` changes state without purging
the receive queue. `__unix_dgram_recvmsg` can still consume existing messages;
`unix_release_sock` actually discards them. Keep queued file owners in the
component effect ledger until a receive or final socket release drops them.

There is a related readiness trap: after the queue was drained, shutdown
datagram sockets still reported `POLLIN`, but nonblocking receive returned
`EAGAIN`. `unix_dgram_poll` reports the receive-shutdown state independently
of queue contents. Readiness cannot stand in for an ownership check or an
actual receive result.

This native diagnostic executes no eBPF or replacement. Writers and control
also pin native code, and blocking receive was not measured.
[Analysis and retained raw path](../../experiments/proto/scm-rights-read-shutdown/analysis.md).
