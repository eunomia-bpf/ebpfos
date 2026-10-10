# A queued socket can retain files inside its own receive queue

The [nested-receiver prototype](../../experiments/proto/scm-rights-nested-receiver/README.md)
and [32-case CSV](../../experiments/proto/scm-rights-nested-receiver/measurements.csv)
ran in real KVM Linux. Two readers were queued on an inner Unix datagram
receiver; that receiver socket was queued in an outer message. All source
reader and inner receiver descriptors, and both senders, closed.

Both reader files remained present through a 30 ms hold. Recovering the
socket and its inner message preserved both original object layouts and
checked payloads. Discarding the outer message, closing the outer receiver,
or closing the recovered inner socket instead released both readers. All
64 objects were freed with clean release snapshots.

The trap is checking only direct descriptors or a single receive queue when
retiring a component. `scm_fp_copy` can retain a socket file just as it retains
a reader file; that socket retains its own queued files. The ownership path
can continue through intermediate kernel objects even when none has a live
descriptor. The ledger needs those edges until final release drops the chain.

This native diagnostic executes no eBPF or replacement. Writers and control
also retain native code. All releases were visible at the first inspection;
the observation-loop timing is not release latency. The setup is acyclic
and does not establish garbage-collector behavior for ownership cycles.
[Analysis and retained raw path](../../experiments/proto/scm-rights-nested-receiver/analysis.md).
