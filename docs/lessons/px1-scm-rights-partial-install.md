# SCM_RIGHTS descriptor exhaustion retains the installed prefix

Linux can publish file descriptors before an ancillary receive runs out of
slots. Treating truncation as an all-or-nothing failure would discard owners
that still reach the original file's methods and layout.

## What happened

On 2026-10-10 [fafa83e9](https://github.com/eunomia-bpf/ebpfos/commit/fafa83e9),
The [partial-install prototype](../../experiments/proto/archive/process-versions/scm-rights-partial-install/README.md)
and [36-case CSV](../../experiments/proto/archive/process-versions/scm-rights-partial-install/measurements.csv)
ran in real KVM Linux. Two separate reader files were queued, their source
descriptors and sender closed, and the receiver given zero, one or two free
descriptor slots with enough ancillary space for both files.

All twelve one-slot cases returned the data byte and `MSG_CTRUNC`, retained
the first installed reader and released the second reader when the message
was consumed. The first descriptor kept its original object's methods,
passed a payload check and survived the imposed 30 ms hold. All 72 objects
across 36 cases were eventually freed; no reader released with active calls
or registered waits.

Raw is `results/px1-scm-rights-partial-install-20261010a/`; the
[analysis](../../experiments/proto/archive/process-versions/scm-rights-partial-install/analysis.md)
records four-vCPU/512-MiB KVM, Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2. Thirty-six installed readers
each returned their object's checked 32-byte payload (1,152 compared bytes).
A following nonblocking receive returned EAGAIN in every case, showing
message consumption even with truncation. Reader presence observes final
file release, not a numeric reference count; repeated module totals are not
summed across CSV rows.

## Root cause

`scm_detach_fds` in `kernel/net/core/scm.c` publishes a prefix, stops on error,
reports truncation and destroys the temporary file list. `receive_fd` in
`kernel/fs/file.c` has already acquired a separate reference for each
published descriptor. Inference: interpreting receive status as rollback
confuses temporary message ownership with independently published descriptor
ownership. [Source and measured close order](../../experiments/proto/archive/process-versions/scm-rights-partial-install/analysis.md).

## Options and trade-offs

An all-or-nothing transfer model is simpler but changes Linux's visible
prefix and file lifetime. Preserving each installation and its separate
release requires finer compiler/runtime effect accounting and keeps the
original methods reachable. Keeping old code indefinitely is conservative
but prevents reclamation; reclaiming at message consumption alone is too
early. Stock memory admission does not establish these ownership/drain facts.
[Design component ownership and switching](../design.md) needs actual owners,
typed exports and the real release boundary. Receive/close intervals include
syscall and coordination work, with no eBPF or replacement cost; they cannot
select a retirement policy. [Timing scope and outlier](../../experiments/proto/archive/process-versions/scm-rights-partial-install/analysis.md).

## Decision and rule location

Record each installed file owner in the component's
effect ledger, even when the enclosing receive reports incomplete ancillary
delivery. Releasing the queued references cannot retire code still reachable
through that prefix. This is an obligation under [design Components, data
and versions](../design.md), not a newly implemented runtime ledger. The
prototype preserves native Linux as the oracle under [AGENTS.md](../../AGENTS.md).

## Notice it early

Vary descriptor capacity independently of ancillary capacity. Test zero,
one and two free slots with both send orders, inspect each installed file's
payload/method, consume the queue and close owners separately. Keep absent
calls separate from zero-time calls and retain unexplained timing outliers.
[Case matrix](../../experiments/proto/archive/process-versions/scm-rights-partial-install/measurements.csv).

This native diagnostic tests ownership and original-layout dispatch. It
executes no eBPF or replacement and does not establish behavior for every
receive failure. Companion writers and control also retain native module
code. [Analysis and raw path](../../experiments/proto/archive/process-versions/scm-rights-partial-install/analysis.md).

## Related lessons

[Queued file owners](px1-scm-rights-queued-file.md),
[peek-created owners](px1-scm-rights-peek-owners.md),
[file versus active call](px1-pipe-inflight-fd-rebind.md).
