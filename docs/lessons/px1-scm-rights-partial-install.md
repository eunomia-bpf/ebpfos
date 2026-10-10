# SCM_RIGHTS descriptor exhaustion retains the installed prefix

The [partial-install prototype](../../experiments/proto/scm-rights-partial-install/README.md)
and [36-case CSV](../../experiments/proto/scm-rights-partial-install/measurements.csv)
ran in real KVM Linux. Two separate reader files were queued, their source
descriptors and sender closed, and the receiver given zero, one or two free
descriptor slots with enough ancillary space for both files.

All twelve one-slot cases returned the data byte and `MSG_CTRUNC`, retained
the first installed reader and released the second reader when the message
was consumed. The first descriptor kept its original object's methods,
passed a payload check and survived the imposed 30 ms hold. All 72 objects
across 36 cases were eventually freed; no reader released with active calls
or registered waits.

The trap is assuming a truncated receive rolls back file installation.
`scm_detach_fds` in `kernel/net/core/scm.c` publishes a prefix, stops on error,
reports truncation and destroys the temporary file list. `receive_fd` in
`kernel/fs/file.c` has already acquired a separate reference for each
published descriptor. Record each installed file owner in the component's
effect ledger, even when the enclosing receive reports incomplete ancillary
delivery. Releasing the queued references cannot retire code still reachable
through that prefix.

This native diagnostic tests ownership and original-layout dispatch. It
executes no eBPF or replacement and does not establish behavior for every
receive failure. Companion writers and control also retain native module
code. [Analysis and raw path](../../experiments/proto/scm-rights-partial-install/analysis.md).
