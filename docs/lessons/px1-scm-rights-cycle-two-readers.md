# One reader file can retain several entered calls after collection

The [two-reader prototype](../../experiments/proto/scm-rights-cycle-two-readers/README.md)
and [32-case CSV](../../experiments/proto/scm-rights-cycle-two-readers/measurements.csv)
ran in real KVM Linux. Two threads entered reads through the same reader
file before every reader descriptor and external socket root closed.

Collection released the inactive peer reader within 1.420–7.075 ms of request
start, leaving both entered reads alive. One payload completed only one
read; a targeted non-restarting signal likewise interrupted only its chosen
attempt. After the first worker returned and was joined, the shared reader
still had one active body and waiter for 30.114–30.325 ms. The second payload
then completed its sibling and allowed final reader-file release. All 48
payload reads matched 1,536 bytes and all 64 objects were freed.

The trap is treating one object, open file description or queued registration
as one invocation. Reader presence stayed 1 with two active calls, and stayed
1 after the first completion. Each attempt retained a file reference and
its own wait. Collection removes queued references, and joining one caller
joins that caller; neither action establishes that the remaining user has
released the original methods and data.

This extends [the single sleeping-reader result](px1-scm-rights-cycle-sleeping-reader.md)
with two overlapping users of the same file, and parallels
[periodic callback multiplicity](px1-periodic-callback-multiplicity.md).
The lifetime obligation covers every entered user. These diagnostic counters
do not prescribe per-call product accounting: the design's quiescence
protocol must establish the same property.

This native diagnostic executes no eBPF or component replacement. Control
and writers also pin native module code. Active counters decrement before
C return and do not prove frame quiescence; registered-queue presence is
Boolean rather than a queue-entry count. Measured holds are bounded
observations, not a fairness, completion or timing guarantee.
[Analysis and retained raw path](../../experiments/proto/scm-rights-cycle-two-readers/analysis.md)
record all timing outliers; no console repair was needed.
