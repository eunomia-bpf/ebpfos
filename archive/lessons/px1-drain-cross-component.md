# A component's zero active count can precede a future old entry

Draining only a component's current active calls can miss old calls still
running elsewhere that will enter it later. Permission to finish those
dependencies and the set that must quiesce are separate switching obligations.

## What happened

On 2026-10-10, [dc248ac2](https://github.com/eunomia-bpf/ebpfos/commit/dc248ac294188c9bf25e73211d79886b02224e23)
published the [native KVM prototype](../../experiments/proto/archive/runtime/drain-cross-component/README.md). It
admitted one parent into each of two components, closed both gates and let each
parent make a local descendant call followed by a cross-call to the other.
Permissions limited to the originating component stalled both drains in all
16 cases, despite successful local descent.

Permissions covering the pair allowed progress. With each manager draining
only its own active count, however, all 16 cases published the first parent's
component before the second parent's old cross-call subsequently entered it.
The local count was zero at publication, but an old caller remained active
outside that component and could still reach its entry. A paired-count drain
with the same pair permissions progressed in 16 controls without old entries
after publication. Unrelated callers remained excluded in all 48 cases.

## Root cause

Admitting an old dependency and deciding which calls must finish before
publication are separate obligations. A component's local count alone did not
establish absence of future old entries. The paired control uses a known
dependency and parent-held lifetime; it supplies no general call-closure
discovery, layout compatibility or code-retirement proof. All actual native
text/storage stayed resident, so the early entry was observed without an
unsafe access to retired code. Stalls were measured in bounded windows and
released with a diagnostic override, not left hung indefinitely.

## Options and trade-offs

Origin-only permission excludes new unrelated work but stalls all sixteen
tested cross-component dependencies. Pair permission restores progress, yet
local draining still publishes before the other parent's old entry. Pair
draining accounts for both known parents at broader waiting and tracking effort;
it is no discovery algorithm for arbitrary dependencies. Retiring by elapsed
time or a local zero count would ignore the measured future entry. The fixture
uses per-call counters as diagnostics; [Design Safety/Performance](../../docs/design.md)
requires whole-call quiescence without ordinary-call accounting. Implementing
that compiled protocol remains open. No BPF acceptance, runtime overhead or
universal drain bound is measured here.

## Decision and rule location

The experiment retains origin-only stalls and early publication as unsafe
controls, with paired draining only for this known two-component relation.
[Design's switching safety](../../docs/design.md) owns the stronger product obligation:
old code/data must not retire while a live old call can still reach them.
Generation tags and resident native code do not prove reclamation.

[Analysis and raw path](../../experiments/proto/archive/runtime/drain-cross-component/analysis.md)
and the adjacent [98-record CSV](../../experiments/proto/archive/runtime/drain-cross-component/measurements.csv)
retain the 96 component records from 48 cases. Raw remains under
`results/px1-drain-cross-component-20261010a/`. The guest retains a watchdog
remote-CPU read timeout with no diagnosed cause; instrumented intervals include
controller handoffs and scheduling and are not policy performance rankings.

## Notice it early

Let one parent return and expose the zero local count while another parent
still holds permission to enter it. Record destination publication and that
later entry separately. Keep unrelated callers closed, and distinguish a
diagnostically rescued stall from unaided drain progress. The recorded case
order exposes this condition without retiring code.

## Related lessons

[Nested admission](px1-drain-nested-admission.md),
[release-work descendants](px1-release-work-descendant.md),
[whole-call switching scope](switching-proof-scope.md).
