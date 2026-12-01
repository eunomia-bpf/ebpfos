# RCU protection does not freeze a parent field

A saved pointer and a fresh field load can name different live objects inside
the same RCU-protected read. Retaining lifetime protection does not establish
that reloading preserves the source's chosen object.

## What happened

[629a25e8](https://github.com/eunomia-bpf/ebpfos/commit/629a25e82a0de6cb9e9935602dde0856c1912a96) publishes the control below on 2026-10-10.

On 2026-10-10 PX3 ran the
[native parent-replacement prototype](../../experiments/proto/archive/native-abi/rcu-parent-reload/analysis.md)
in one four-vCPU KVM guest. CPU 0 saved generation 1; CPU 1 published
generation 2 and queued the old parent's RCU callback before acknowledging
the reader. In all 128 replacement trials, the saved pointer retained its
generation-1 payload while a new load selected generation 2. All 128 stable
controls selected generation 1 twice. Half of each set ran in actual hard
timer interrupts, with IRQs disabled. Half ended a nested local RCU scope
after saving the pointer, while keeping an outer scope active.

No protected reader observed retirement of its saved object, and no callback
observed the reader's inside flag. All 256 trials retained their IRQ and
preemption boundary state and completed without handshake timeouts. Raw:
`results/px3-rcu-parent-reload-20261010-01/`; the linked README is the committed
analysis and its adjacent [CSV](../../experiments/proto/archive/native-abi/rcu-parent-reload/measurements.csv)
contains every case, result and guest exit. Linux was the existing native
`7.1.8-00269-gb809cfaaf37b-dirty` #63 image; the module used GCC 13.3.0.

## Root cause

The [earlier compiled qualifier control](rcu-pointer-qualifier-after-unlock.md)
showed that ending a local scope revoked the saved pointer's qualifier for a
typed helper, while a fresh field load admitted. Its parents stayed stable.
This new native result demonstrates why the accepted fresh load cannot
automatically repair that rejected use: it can change the object and value
that unmodified Linux source intended to retain. No verifier was invoked in
the replacement experiment; it supplies a semantic counterexample, not a
new qualifier rule or admission result.

The actual outer scope keeps the old allocation live while publication changes which allocation the field selects. Conflating those two facts would turn a verifier-friendly fresh load into a different source observation. No failed reclamation or use-after-free is needed for this counterexample. [Replacement/stable matrix](../../experiments/proto/archive/native-abi/rcu-parent-reload/analysis.md).

## Options and trade-offs

Keeping the original value and an appropriate protection scope preserves the
observed object choice. Taking another field load requires source permission
to observe a new parent. Preserving the appropriate original scope can cost scope/qualifier analysis and must respect Linux's context and sleeping rules. Introducing locking could stabilize a field but changes synchronization and runtime cost; removing a verifier qualifier check would weaken analysis. Holding old objects indefinitely avoids immediate retirement at memory/progress cost without establishing source equivalence. No such product choice was implemented or timed here. [Design P3/P4/P5/P7](../../docs/design.md), [bounded control](../../experiments/proto/archive/native-abi/rcu-parent-reload/analysis.md).

## Decision and rule location

The measured fixture does not establish arbitrary
task-parent updates, an entire replacement protocol, NMI/sleepable safety or
a general reclamation proof. [Design P4/P5/P7](../../docs/design.md) owns source
semantics, replacement and contexts; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest
execution evidence. This lesson adds no product rule or verifier extension.

## Notice it early

Include a concurrent replacement after the source saves its pointer, rather than testing only stable parents. Observe old and new identities/payloads, retain a live outer scope around a nested-scope exit, and record actual task/hard-IRQ context. The [258-row extract](../../experiments/proto/archive/native-abi/rcu-parent-reload/measurements.csv) keeps 256 trials, result and guest exit distinct. Coordinated holds and callback intervals include scheduling/handshakes, not isolated read costs.

## Related lessons

[RCU qualifier after unlock](rcu-pointer-qualifier-after-unlock.md), [reference guard versus context](reference-guard-versus-context-state.md), [type/function safety](function-type-safety-units.md), [memory model](typed-memory-model.md).
