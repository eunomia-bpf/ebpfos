# Losing the last external descriptor need not schedule cycle collection

The [cycle-collection prototype](../../experiments/proto/scm-rights-cycle-collection/README.md)
and [32-case CSV](../../experiments/proto/scm-rights-cycle-collection/measurements.csv)
ran in real KVM Linux. Two Unix datagram receivers each queued the other
receiver and one reader file. A native return probe observed the collector.

Collection with one external receiver descriptor retained both readers.
After that descriptor closed, all 16 quiet controls kept both readers for
30.012–30.576 ms, with no collector return during the interval. Creating and
closing an unrelated empty Unix socket pair then requested collection. All
32 cases observed both reader releases within 1.282–5.034 ms of request start;
all 64 objects were freed with clean release snapshots.

The trap is assuming the last descriptor close promptly destroys a cycle's
queued effects. Socket files still held by queued messages do not reach final
socket release at that close. `unix_release_sock` requests collection on
actual release; `unix_schedule_gc` also has graph-state and preparation
threshold conditions. The ledger must account for scheduling collection of
unreachable cyclic owners, not only tracking their reference counts.

Breaking the cycle and completing final file releases are also distinct.
Linux `fput` may defer final release to task or delayed work. Retirement needs
the actual release completion. This experiment measured collector body time
separately from the larger request-to-release observation interval; it did
not instrument the delayed-release worker or assign each timing gap a cause.

This instrumented native diagnostic executes no eBPF or replacement. Writers
and control also retain native code. The quiet observation establishes a
bounded delay, not a permanent leak or an uninstrumented timing guarantee.
[Analysis, failed-build diagnostic and retained raw paths](../../experiments/proto/scm-rights-cycle-collection/analysis.md).
