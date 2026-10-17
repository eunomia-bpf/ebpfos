# A retained non-socket file does not root its owning socket cycle

A retained non-socket file protects itself without making the socket cycle
that holds it reachable. Treating ownership as a bidirectional relation
would either keep an unreachable cycle forever or release the independently
owned file too early. [Source and control](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/analysis.md).

## What happened

On 2026-10-10 [600db9df](https://github.com/eunomia-bpf/ebpfos/commit/600db9df664e54b7466ebda156a657767c084cdd)
published the [retained-reader prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/README.md)
and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/measurements.csv)
ran in real KVM Linux. Two Unix datagram receivers each queued the other
receiver and a native reader file. A duplicate of one reader remained open
after all external receiver descriptors closed.

Collection released the unretained reader within 1.214–2.328 ms of request
start, while the retained reader kept its original methods and returned all
1,024 checked bytes under the opposite task creation selector. A further
30.114–30.256 ms hold left that reader present. Its own final close released
it cleanly; all 64 objects were freed.

The four-vCPU/512-MiB guest is native #63 Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC/G++ 13.3.0, GNU ld 2.42 and QEMU
8.2.2 KVM. Raw `results/px1-scm-rights-cycle-retained-reader-20261010a/`
retains compressed output and 67 instrumented collector returns, with no
missed instances. Request-to-release includes trigger, scheduling and polling;
body elapsed time includes preemption. Repeated module totals are not summed.
[Complete analysis/CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/analysis.md).

## Root cause

The trap is treating a retained leaf file as a root for every object that
holds it. The Unix collector's graph represents passed socket files and
tests their external references. A retained non-socket reader does not root
that graph. Discarding messages removes their references to the reader,
while its separately duplicated reference keeps the original reader and
methods alive. The effect ledger needs to account for both kinds of owners.

Every case also read a collector return counter before a subsequent
inspection still found the unretained reader present. Linux final file
release can be deferred separately from dropping queued references. An
observed collector return counter is therefore insufficient evidence that
all file-release callbacks have completed. The counter itself also does not
prove the entire native frame has departed. No delayed-release worker was
instrumented and individual timing gaps are not assigned a cause.

This instrumented native diagnostic executes no eBPF or component replacement.
Control and writers also pin native module code. The results are bounded
observations, not a general graph proof or uninstrumented timing guarantee.
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/analysis.md).

Inference: a leaf's independent reference was confused with an external root
for its owners. `unix_add_edges` skips non-socket files, while the duplicated
descriptor independently retains its original file. Reader presence reports
final endpoint release, not a reference count; socket allocations are not
counted here. [Source explanation](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/analysis.md).

## Options and trade-offs

Keeping every owner alive for any retained leaf avoids early release but
adds leaks beyond Linux's graph semantics. Retiring the leaf with the cycle
changes its still-valid descriptor and original methods. Following the actual
directed ownership edges and independent file references adds compiler/runtime
analysis effort and preserves Linux behavior. The compiled collector and
release paths still need stock pointer/context proofs; this native witness
supplies none. [Design P3–P5 and object-bound views](../design.md) require
preserving the original object until its own users finish, without native
takeover. Instrumented syscall/hold times are neither replacement cost nor a
general release bound. [Measured limits](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/README.md).

## Decision and rule location

[Design Safety and per-process objects](../design.md) own reachability, original
methods and retirement; [the effect-ledger catalog](../idioms/effect-ledger-catalog.md)
owns recorded effects. The control selects no new collector policy or product
accounting scheme. Probe teardown at unload is separate from observing its
return counter. [Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/analysis.md).

## Notice it early

Retain one leaf independently, remove socket roots, and inspect the peer and
retained file separately. Check original methods under another creation
selector, then actual final release at the retained descriptor's close.
Compare collector counter visibility with later release snapshots; they are
different completion observations. [32 cases](../../experiments/proto/archive/process-versions/scm-rights-cycle-retained-reader/measurements.csv).

## Related lessons

[Cycle collection](px1-scm-rights-cycle-collection.md),
[nested ownership](px1-scm-rights-nested-receiver.md),
[sleeping call owner](px1-scm-rights-cycle-sleeping-reader.md),
[socket aliases](px1-scm-rights-socket-alias.md).
