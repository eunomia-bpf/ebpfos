# Matching roles did not identify the publisher owning live FDs

A role number or equal program bytes identifies what can be called, not who holds the live resources. A loader cannot infer permission to replace another publisher’s resources from those values.

## What happened

On 2026-09-23 [commit afea7fc4](https://github.com/eunomia-bpf/ebpfos/commit/afea7fc4) allowed republication when role counts and IDs matched the existing root. Three minutes later [commit 14294361](https://github.com/eunomia-bpf/ebpfos/commit/14294361) withdrew it: another publisher could own the same roles with different live program FDs, and equal tags/digests also failed to identify that owner. The loader returned to initial publication only instead of inventing an identity gate.

The complete [initial planner patch and fixtures](https://github.com/eunomia-bpf/ebpfos/commit/afea7fc42337a80e584103d539f64c5bf7236087) called a matching snapshot an owned root and advanced epoch 7 to 8. Its count/role/overflow mutation controls tested that implementation's predicates, not the missing relation to the actual FD holder. The complete [withdrawal patch](https://github.com/eunomia-bpf/ebpfos/commit/14294361c19f31224ba27fa08e2a90215779b38d) replaces those republication fixtures with refusal even for an exactly matching role set. It also removes the now-unreachable overflow guard and the repeated capacity check: the parsed package was bounded to 16 entries against 20 root slots. This was a narrower initial-publication policy, not a new ownership lookup or a demonstrated replacement run. The reported negative mutation check is attributed to the commit; this audit repeated no fixture or KVM execution.

## Root cause

The first change confused dispatch identity with resource ownership; the correction explicitly identifies the counterexample.

## Options and trade-offs

Blind republication is convenient but can drop another owner’s live FDs. Refusing a nonempty root safely restricts a bootstrap-only loader. A real compiled replacement protocol must use actual held resources, drain and atomic publication; it requires runtime effort while preserving Linux state. Extra self-declared hashes do not prove ownership, affect stock admission or establish performance.

## Decision and rule location

[Design component ownership and replacement](../../docs/design.md) owns real resource holders; [CONTRIBUTING.md](../../CONTRIBUTING.md) rejects checks without a safety property. The historical initial-loader defect was closed; general compiled replacement remains open.

## Notice it early

Test two independent publishers using the same role IDs and identical bytes. Follow FD ownership and the publication/drain lifetime rather than label equality.

## Global-entry refresh recurrence (2026-10-18)

RT's [global-refresh run](../../experiments/rt-live/global-refresh-analysis.md)
prepared an inactive journal for an entry already owned by a second client.
The first client's publication correctly refused and recovered its changed
prefix, but its shutdown diagnostic then compared the native entry with the
second client's old jump after that client legally unlinked. Preparing a
journal did not confer ownership of those captured bytes. The controller now
skips this assertion for a never-published journal and recaptures its baseline
before a later first publication attempt. Separate final KVM pairs check both
clean shutdown after refusal and successful retry after peer release; the
initial failed readback remains under `results/rt-global-refresh-20261018-01/`.
This repairs the diagnostic without adding an identity gate or claiming a
general concurrent-ownership proof.
