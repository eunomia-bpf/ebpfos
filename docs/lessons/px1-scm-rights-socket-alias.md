# Closing a socket descriptor does not destroy an aliased receive queue

The [socket-alias prototype](../../experiments/proto/scm-rights-socket-alias/README.md)
and [36-case CSV](../../experiments/proto/scm-rights-socket-alias/measurements.csv)
ran in real KVM Linux. Each Unix datagram receiver had two descriptors and
one queued message containing two distinct reader files. Source reader
descriptors and sender closed before either receiver descriptor closed.

Closing either receiver descriptor first left both queued readers present
through a 30 ms hold. The remaining descriptor could recover both original
layouts and checked payloads. Consuming without ancillary space or closing
the last receiver descriptor instead released both. All 72 objects were
eventually freed with clean release snapshots.

The trap is treating disposal of the registering descriptor as disposal of
the socket's queued effects. `f_dupfd` in `kernel/fs/file.c` installs another
reference to the same file. The socket release path in `kernel/net/socket.c`
and queue destruction in `unix_release_sock` run when that socket file's
lifetime ends, not on every descriptor close. Keep the socket's queued file
owners in the component ledger while any socket-file owner survives.

This bounded native diagnostic executes no eBPF or replacement; writers and
control also retain native module code. It does not cover concurrent aliases
or socket ownership cycles.
[Analysis and retained raw path](../../experiments/proto/scm-rights-socket-alias/analysis.md).
