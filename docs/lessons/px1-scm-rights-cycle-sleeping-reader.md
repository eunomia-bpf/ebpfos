# Collecting queued owners leaves an entered sleeping call alive

The [sleeping-reader prototype](../../experiments/proto/scm-rights-cycle-sleeping-reader/README.md)
and [32-case CSV](../../experiments/proto/scm-rights-cycle-sleeping-reader/measurements.csv)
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
[Analysis and retained raw path](../../experiments/proto/scm-rights-cycle-sleeping-reader/analysis.md)
record the single exact console-row repair and all timing outliers.
