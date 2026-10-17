# A queued socket can retain files inside its own receive queue

A file can remain reachable through a queued socket's own receive queue after
all direct descriptors close. Counting descriptors or inspecting only one
queue would miss the intermediate owner and allow premature retirement of
the file's original operations. [Native ownership analysis](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/analysis.md).

## What happened

On 2026-10-10 [dcfeec00](https://github.com/eunomia-bpf/ebpfos/commit/dcfeec0017698269545dbc735485b01e2ec31a31)
published the [nested-receiver prototype](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/README.md)
and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/measurements.csv)
ran in real KVM Linux. Two readers were queued on an inner Unix datagram
receiver; that receiver socket was queued in an outer message. All source
reader and inner receiver descriptors, and both senders, closed.

Both reader files remained present through a 30 ms hold. Recovering the
socket and its inner message preserved both original object layouts and
checked payloads. Discarding the outer message, closing the outer receiver,
or closing the recovered inner socket instead released both readers. All
64 objects were freed with clean release snapshots.

The four actions recover/consume both messages, discard the outer message,
close its receiver, or recover then close the inner socket, eight cases each.
The recovering action compares 512 bytes through sixteen original reads and
writes; no read sleeps. Native Linux #63 `7.1.8-00269-gb809cfaaf37b-dirty`
uses four vCPUs/512 MiB, GCC/G++ 13.3.0 and QEMU 8.2.2 KVM. Raw
`results/px1-scm-rights-nested-receiver-20261010a/` retains compressed output.
One exact watchdog message splitting row 28 is removed only from the parsing
view; its recorded fragments are rejoined without invented fields. Omitted
receives remain omitted, and repeated module totals are not summed.
[Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/analysis.md).

## Root cause

The trap is checking only direct descriptors or a single receive queue when
retiring a component. `scm_fp_copy` can retain a socket file just as it retains
a reader file; that socket retains its own queued files. The ownership path
can continue through intermediate kernel objects even when none has a live
descriptor. The ledger needs those edges until final release drops the chain.

This native diagnostic executes no eBPF or replacement. Writers and control
also retain native code. All releases were visible at the first inspection;
the observation-loop timing is not release latency. The setup is acyclic
and does not establish garbage-collector behavior for ownership cycles.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/analysis.md).

Inference: descriptor lifetime was an inadequate proxy for object reachability
and its original method lifetime. The observed chain is outer message → inner
socket → inner message → readers; actual release follows destruction or
transfer of those owners. The presence field records final reader release,
not a numeric reference count. [Source and observations](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/analysis.md).

## Options and trade-offs

Retiring on last direct close is cheap and changes Linux's retained-file
behavior. Tracking only passed reader files misses socket owners; traversing
all ownership edges adds analysis/runtime design effort and preserves their
original methods and layouts. Holding every old version forever avoids early
release but accumulates code/state. Copying or rebinding the queued object to
the receiving task's view would need a migration/equivalence argument and
violates the existing object's view in these controls. [Design object binding
and effect ledger](../design.md) instead require the compiled runtime to
retain reachable owners until final release. The native module is a semantic
oracle, not a product compatibility route; stock verification must still prove
the compiled ownership operations. Syscall/hold intervals measure no ledger
overhead, switching cost or general release latency. [Measured scope](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/analysis.md).

## Decision and rule location

[Design per-process objects and Safety](../design.md) own object-bound methods,
effect reversal and retirement. [The effect-ledger catalog](../idioms/effect-ledger-catalog.md)
records ownership obligations; no new native takeover or per-call staging is
introduced. The prototype supplies the indirect ownership witness and leaves
compiled switching/closure admission open. [README](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/README.md).

## Notice it early

Follow files passed inside socket messages through each intermediate socket's
receive queue, including after every source descriptor and sender closes.
Compare recovery, discarded ancillary data and receiver release. Observe the
actual release callback separately from the object's writer-held allocation;
do not interpret a first inspection's clock interval as release latency.
[32-case control](../../experiments/proto/archive/process-versions/scm-rights-nested-receiver/measurements.csv).

## Related lessons

[Queued-file ownership](px1-scm-rights-queued-file.md),
[socket aliases](px1-scm-rights-socket-alias.md),
[cycle collection](px1-scm-rights-cycle-collection.md),
[finite switching models](switching-proof-scope.md).
