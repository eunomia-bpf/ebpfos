# Losing the last external descriptor need not schedule cycle collection

Removing the last external descriptor does not necessarily schedule collection
of socket files retained by their own queued ownership cycle. A retirement
protocol that waits for reference counts alone can keep unreachable effects
alive; declaring them released at last close can retire code too early.
[Native collection analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/analysis.md).

## What happened

On 2026-10-10 [d5b5908c](https://github.com/eunomia-bpf/ebpfos/commit/d5b5908c4ac0d95d4b61ed3ddfb29468f91f25e2)
published the [cycle-collection prototype](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/README.md)
and [32-case CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/measurements.csv)
ran in real KVM Linux. Two Unix datagram receivers each queued the other
receiver and one reader file. A native return probe observed the collector.

Collection with one external receiver descriptor retained both readers.
After that descriptor closed, all 16 quiet controls kept both readers for
30.012–30.576 ms, with no collector return during the interval. Creating and
closing an unrelated empty Unix socket pair then requested collection. All
32 cases observed both reader releases within 1.282–5.034 ms of request start;
all 64 objects were freed with clean release snapshots.

The actual native image is four-vCPU/512-MiB #63 Linux
`7.1.8-00269-gb809cfaaf37b-dirty`, GCC/G++ 13.3.0, QEMU 8.2.2 KVM.
Sixty-nine collector calls enter/return with no missed probe instances;
one collection interval includes two returns, so last-body duration differs
from the body sum. Instrumented elapsed time includes preemption/scheduling,
and request-to-release observation includes the trigger and polling. Raw
`results/px1-scm-rights-cycle-collection-20261010b/` retains compressed bytes.
The preceding run a is only a failed host build (`-Werror=unused-function`),
with its own [diagnostic CSV](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/build-diagnostic.csv).
No execution is attributed to that attempt. [Full analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/analysis.md).

## Root cause

The trap is assuming the last descriptor close promptly destroys a cycle's
queued effects. Socket files still held by queued messages do not reach final
socket release at that close. `unix_release_sock` requests collection on
actual release; `unix_schedule_gc` also has graph-state and preparation
threshold conditions. The ledger must account for scheduling collection of
unreachable cyclic owners, not only tracking their reference counts.

Breaking the cycle and completing final file releases are also distinct.
Linux `fput` may defer final release to task or delayed work. Retirement needs
the actual release completion. This experiment measured collector body time
separately from the larger request-to-release observation interval; it did
not instrument the delayed-release worker or assign each timing gap a cause.

This instrumented native diagnostic executes no eBPF or replacement. Writers
and control also retain native code. The quiet observation establishes a
bounded delay, not a permanent leak or an uninstrumented timing guarantee.
[Analysis, failed-build diagnostic and retained raw paths](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/analysis.md).

Inference: external reachability, collector scheduling, cycle breaking and
final file release were collapsed into one retirement event. The source
paths and measured quiet controls distinguish them; the experiment does not
identify every scheduling trigger or attribute individual delays to deferred
`fput`. Reader presence observes endpoint release while companion writers
still retain the allocation. [Source/measurement boundaries](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/analysis.md).

## Options and trade-offs

Reference counting is cheap and preserves ordinary Linux ownership, but it
does not reclaim these cycles by itself. Forcing release at last external close
changes reachable-object semantics and can break callback lifetime. Compiling
Linux's existing reachability collector and its scheduling/release paths costs
more closure and context work, preserves Linux semantics, and fits [Design
P2–P5](../design.md). A new eager collector would need its own equivalence,
concurrency and stock-verifier argument; this bounded control does not justify
it. Waiting forever avoids early retirement but leaks retained code/state.
The native probe adds timing cost and is diagnostic instrumentation, not a
runtime native dependency. No stock admission, ledger overhead or general
collection latency was measured. [Native scope](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/README.md).

## Decision and rule location

[Design Safety](../design.md) owns effect reversal and retirement after actual
completion; [the effect-ledger catalog](../idioms/effect-ledger-catalog.md) and
[reference-count idiom](../idioms/reference-counts.md) keep ownership/lifetime
obligations. This prototype adds a scheduling witness, not a new collector
policy or admission rule. A collector return counter alone is not proof that
all native frames have left; unload tears down the probe instances separately.
[Analysis](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/analysis.md).

## Notice it early

Construct a rooted socket cycle, collect while one external root survives,
then distinguish quiet last-close observation from an explicit ordinary
collection trigger. Observe reader release separately from collector returns
and body timing. Keep bounded holds, instrumentation and omitted operations
explicit. [Thirty-two observed cases](../../experiments/proto/archive/process-versions/scm-rights-cycle-collection/measurements.csv).

## Related lessons

[Nested receiver ownership](px1-scm-rights-nested-receiver.md),
[queued-file ownership](px1-scm-rights-queued-file.md),
[reader exit and final release](px1-pipe-reader-exit.md),
[finite switching models](switching-proof-scope.md).
