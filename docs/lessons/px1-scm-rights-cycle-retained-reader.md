# A retained non-socket file does not root its owning socket cycle

The [retained-reader prototype](../../experiments/proto/scm-rights-cycle-retained-reader/README.md)
and [32-case CSV](../../experiments/proto/scm-rights-cycle-retained-reader/measurements.csv)
ran in real KVM Linux. Two Unix datagram receivers each queued the other
receiver and a native reader file. A duplicate of one reader remained open
after all external receiver descriptors closed.

Collection released the unretained reader within 1.214–2.328 ms of request
start, while the retained reader kept its original methods and returned all
1,024 checked bytes under the opposite task creation selector. A further
30.114–30.256 ms hold left that reader present. Its own final close released
it cleanly; all 64 objects were freed.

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
[Analysis and retained raw path](../../experiments/proto/scm-rights-cycle-retained-reader/analysis.md).
