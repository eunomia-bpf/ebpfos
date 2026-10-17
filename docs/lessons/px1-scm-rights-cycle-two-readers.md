# One reader file can retain several entered calls after collection

One open file description can retain several entered calls and their separate
waits. Finishing one call after collecting queued owners does not join its
sibling; object presence or a nonempty queue alone cannot count these users.
[Native multiplicity analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/analysis.md).

## What happened

On 2026-10-10 [78267a92](https://github.com/eunomia-bpf/ebpfos/commit/78267a92c0d5c796bb0c8605c9e3b45b4ed121d1)
published the [two-reader prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/README.md)
and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/measurements.csv)
ran in real KVM Linux. Two threads entered reads through the same reader
file before every reader descriptor and external socket root closed.

Collection released the inactive peer reader within 1.420–7.075 ms of request
start, leaving both entered reads alive. One payload completed only one
read; a targeted non-restarting signal likewise interrupted only its chosen
attempt. After the first worker returned and was joined, the shared reader
still had one active body and waiter for 30.114–30.325 ms. The second payload
then completed its sibling and allowed final reader-file release. All 48
payload reads matched 1,536 bytes and all 64 objects were freed.

The 32 cases contain 64 entered reads, 48 successful payload reads and sixteen
non-restarting EINTR attempts, with exactly two entries per selected object.
Data-first workers win eight cases each; this establishes no fairness or entry
order. Native #63 Linux `7.1.8-00269-gb809cfaaf37b-dirty`, four vCPUs/512 MiB,
GCC/G++ 13.3.0, GNU ld 2.42 and QEMU 8.2.2 KVM are recorded. Raw
`results/px1-scm-rights-cycle-two-readers-20261010a/` retains all outliers,
79 instrumented collector returns and intact console rows. [Analysis/CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/analysis.md).

## Root cause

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
[Analysis and retained raw path](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/analysis.md)
record all timing outliers; no console repair was needed.

Inference: file identity or registered queue presence was used as a proxy
for invocation multiplicity. In this shared descriptor table, each
`__fget_light` attempt owns its own reference; the collector drops only queued
references. The queue's `registered` field is Boolean, and reader presence
stays one for either one or two entered users. [Source/observations](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/analysis.md).

## Options and trade-offs

Joining one worker is cheap and proves only that worker's completion.
Treating one object as one user can retire the sibling's methods and data too
early. Diagnostic per-call counters expose multiplicity but impose overhead
and decrement before actual C return; they are not the product protocol.
Quiescent-state detection covering every CPU/task preserves whole-call
versions without per-call accounting, at greater runtime/context design effort.
Explicit wait restart/migration needs a source-effect argument and is untested
here. [Design P4–P7 and Safety](../design.md) require these properties; compiled
reference/wait operations still need stock verification. Measured holds and
wakeup intervals include scheduling and establish no switching cost or
eventual-completion guarantee. [Scope](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/README.md).

## Decision and rule location

[Design Safety/Performance](../design.md) owns whole-call retirement and no
ordinary per-call switch cost; [wait handover](../idioms/wait-handover.md) and
[effect ledger](../idioms/effect-ledger-catalog.md) own continuation/effect
obligations. This native pipe-like fixture ignores file position and is not
the full Linux pipe closure or an eBPF replacement implementation.
[Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/analysis.md).

## Notice it early

Enter two reads through the same file, observe two sleeping tasks, then close
descriptors and collect queued owners. Complete one with one payload or a
targeted signal, join it, and inspect the remaining call/wait before the second
completion. Distinguish the queue's Boolean presence from entry count, and
worker join from a pre-return counter. [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-two-readers/measurements.csv).

## Related lessons

[Single sleeping owner](px1-scm-rights-cycle-sleeping-reader.md),
[retained leaf](px1-scm-rights-cycle-retained-reader.md),
[periodic callback multiplicity](px1-periodic-callback-multiplicity.md),
[entered descriptor binding](px1-pipe-inflight-fd-rebind.md).
