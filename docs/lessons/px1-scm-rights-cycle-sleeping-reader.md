# Collecting queued owners leaves an entered sleeping call alive

Collecting queued owners does not cancel or join a sleeping call that already
holds the same file. Retirement based on queue destruction or descriptor
absence would miss that call's original method, data and registered wait.
[Native lifetime analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/analysis.md).

## What happened

On 2026-10-10 [30ba676b](https://github.com/eunomia-bpf/ebpfos/commit/30ba676bec1fb3a92a3877cd5ffdc634e2572ab2)
published the [sleeping-reader prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/README.md)
and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/measurements.csv)
ran in real KVM Linux. Two Unix datagram receivers queued each other and
two native readers. One thread entered a read before all reader descriptors
and external socket roots closed.

Collection released the inactive peer reader within 1.443–3.431 ms of request
start. The entered reader still had one active body and registered wait for
another 30.116–30.221 ms, despite no reader descriptor remaining. Sixteen
data wakes returned all 512 checked bytes using the original methods under
the opposite creation selector. Sixteen non-restarting signals returned
`EINTR`; each attempt entered only once. Both paths removed their waits and
released their reader files cleanly. All 64 objects were freed.

Native #63 Linux `7.1.8-00269-gb809cfaaf37b-dirty` uses four vCPUs/512 MiB,
GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2 KVM. Raw
`results/px1-scm-rights-cycle-sleeping-reader-20261010a/` retains compressed
logs and 74 instrumented collector returns. One exact watchdog message is
removed only from a parsing view to rejoin a split row. Request/hold/wakeup
intervals include scheduling and inspection, not isolated release or switch
cost. [Analysis and adjacent CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/analysis.md).

## Root cause

The trap is using collection of a component's queued owners as evidence that
every call using its objects has ended. A read in a shared descriptor table
takes a file reference for its entered attempt. The socket collector drops
queued references but does not revoke that attempt, move its wait or restart
it. The effect ledger must distinguish queued ownership from entered calls
and their live waits before methods or layouts can retire.

This extends [the descriptor replacement result](px1-pipe-inflight-fd-rebind.md)
and [the retained-reader collection result](px1-scm-rights-cycle-retained-reader.md):
the separate owner here is a sleeping call with no installed reader alias.
A collector return counter also preceded peer final release in every case;
it remains insufficient evidence of completed file cleanup or native frame
quiescence. Final release can be deferred separately, and its worker was not
instrumented.

This native diagnostic executes no eBPF or component replacement. Control
and writers also pin native code; active counters decrement before C return.
The measured holds and clean releases are bounded observations, not proof
of arbitrary call completion or an uninstrumented timing guarantee.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/analysis.md)
record the single exact console-row repair and all timing outliers.

Inference: removing queued references was confused with completing every
entered use. `ksys_read` selects the file for an attempt and `__fget_light`
retains a reference for this shared descriptor table; the collector's socket
graph does not revoke it. Its wait persists until data or a non-restarting
signal completes that attempt. [Source/observations](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/analysis.md).

## Options and trade-offs

Waiting for natural call completion preserves this Linux attempt but may pin
old code through a long wait. Cancelling or replaying at collection is simpler
and changes measured wait, signal and byte effects. The design's explicit
restart points require preserving source-visible progress and errors, with
more continuation/context work; this prototype tests no migration or restart.
Quiescent-state retirement must cover entered users separately from effect
reversal, without prescribing diagnostic per-call counters on the product
path. [Design P4/P5/P7 and Performance](../design.md) require that property.
Stock admission of the compiled wait/collector closure remains open; timings
establish neither fairness nor switching overhead. [Scope](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/README.md).

## Decision and rule location

[Design Safety](../design.md) owns whole-call versions, defined wait restart
points and retirement after quiescence; [wait handover](../idioms/wait-handover.md)
records the continuation obligations. The native witness adds no product
cancel/restart mechanism or verifier exception. [Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/analysis.md).

## Notice it early

Observe method entry, a registered wait and sleeping task before closing all
descriptors. After collecting queued owners, inspect that entered call and
inactive peer separately. Finish with data and non-restarting signal, record
entry multiplicity and cleanup, and distinguish user return/thread join from
a counter decremented before C return. [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-sleeping-reader/measurements.csv).

## Related lessons

[Retained leaf ownership](px1-scm-rights-cycle-retained-reader.md),
[two entered reads](px1-scm-rights-cycle-two-readers.md),
[descriptor replacement during a call](px1-pipe-inflight-fd-rebind.md),
[bounded switching models](switching-proof-scope.md).
