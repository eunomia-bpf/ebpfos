# A duplicate pipe queue keeps page references and methods beyond RCU

A grace period and closure of the original owners leave another pipe's
queued page and stored methods alive. Waiting for entered calls is therefore
insufficient to retire code that independently owned buffers can invoke later.

## What happened

On 2026-10-10 [e54b658ef](https://github.com/eunomia-bpf/ebpfos/commit/e54b658ef)
published this native control, its [analysis and CSV](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/analysis.md).
The [native KVM prototype](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/README.md)
used actual `tee` to duplicate anonymous or file-backed pipe buffers, with
independent writes as controls. All 48 duplicates shared the original page
and operations table, and every `tee` added one page reference. Closing the
original pipe and source file in either order left reference count 1 in the
survivor. An actual `synchronize_rcu` and a 3/20 ms hold did not change it.

All 24 file-page duplicates retained their confirm/release operations after
the file-cache mapping disappeared. They returned the byte changed through
the source file, while independent queues and anonymous seeds retained their
original byte. All 96 survivors returned every queued byte and reached EOF.
The native grace periods lasted 5.45962–73.19402 ms without removing the live
queue reference.

A completed grace period ends preexisting RCU readers; it does not dispose of
an object that another queue still owns. Runtime retirement must follow
operation-bearing objects created by duplication and handoff, beyond the
original registration or data owner. Removing the original object and
waiting for entered calls does not remove those stored future call targets.
The duplicated buffer also carries altered metadata: `tee` clears its merge
flag even when the original anonymous buffer remains mergeable.

## Root cause

Linux's `link_pipe` takes another page reference through the source `get`
method and copies the buffer, including its operations, to another queue.
Closing the original owners does not consume that second buffer. RCU joins
the covered earlier readers rather than reversing the independent ownership.
[Source explanation and measured snapshots](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/analysis.md).

[Analysis and its adjacent 59,278-byte CSV](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/analysis.md)
cover `results/px1-tee-pipe-buffer-lifetime-20261010a/`, with compressed raw
retained. There are 96 cases, 864 snapshots and 131,328 returned bytes. This
bounded experiment kept all native code resident and did not retire code,
rebind methods, migrate layouts or demonstrate compiled eBPF admission.

The carrier uses four-vCPU/512-MiB KVM with QEMU 8.2.2 and native Linux
`b809cfaaf37b-dirty #63`, GCC/G++ 13.3.0 and GNU ld 2.42. The retained
clocksource-watchdog/TSC messages and four exact serial insertions qualify
its timing observations; all bytes are rejoined from retained fragments.
No BPF compiler, verifier or JIT ran. [Execution and extraction scope](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/analysis.md).

## Options and trade-offs

These alternatives are inferred. Draining only the original registration
and waiting for RCU costs less tracking but misses the measured future
method references. Copying queued bytes into a new private queue loses shared
file mutations, source offsets and buffer metadata unless all are modeled;
the independent-write control already produces different bytes. Tracking
the page and operations on each duplicated buffer preserves Linux behavior
and fits [Design Safety and object operations](../../docs/design.md), at greater
compiler/runtime ownership effort. Rebinding stored entries or retaining old
code until the last such owner disappears are possible runtime choices;
neither was tested in this fixture. No ordinary-call or retirement-cost
comparison selects between them.

All compiled methods still require stock admission with correct types and
contexts. Native lifetime observations grant no BPF pointer permission or
layout-migration proof. The design's effect ledger and quiescence obligation
must include these future call targets; it cannot replace source reference
and locking discipline with a guessed count.

## Decision and rule location

The [prototype](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/README.md)
retains this concrete retirement obligation. No product switch, migration or
code unloading was implemented. The [reference-baseline lesson](pipe-page-reference-count-includes-non-pipe-holders.md)
owns the separate host oracle failure. Design Safety owns quiescence,
rebinding and abstract-state preservation; the live-queue obligation remains
open for the compiled runtime.

## Notice it early

After duplication, close original owners in both orders and inspect the
survivor after an actual grace period. Check page and stored methods
separately, mutate shared file bytes, and consume to EOF; descriptors alone
do not describe all queued ownership. Retain timing/context disturbances
instead of using a grace-period sample as a general retirement bound.
[Snapshots and returned bytes](../../experiments/proto/archive/process-versions/tee-pipe-buffer-lifetime/analysis.md).

## Related lessons

[Reference baselines](pipe-page-reference-count-includes-non-pipe-holders.md),
[spliced pages](px1-spliced-pipe-page-ownership.md),
[published rollback references](px1-rollback-published-reference.md).
