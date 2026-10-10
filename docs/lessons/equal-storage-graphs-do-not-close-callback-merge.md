# Equal storage graphs did not close a merged callback field

Two pointer inputs can have equal record storage while carrying distinct BTF
identities and producer histories. Selecting one input's callback field or
target set from storage equality alone would omit the other source path's
call contract.

## What happened

On 2026-10-10, [4ed45630](https://github.com/eunomia-bpf/ebpfos/commit/4ed45630086fda29ece150afe510e5e4561f698f)
queried `fwnode_full_name_string` and `ktime_get_with_offset` with LLVM 18.1.3
against canonical IR/BTF in place. The firmware pointer PHI joins records
41803/41804 from its parameter and `fwnode_get_nth_parent` result. Their complete
storage graphs match, but nominal identities differ; all three ops reads lose
their field. This root blocks 1,180 core and 13,680 image roots in the completed
WK `110731` source graph. The fourth query retains `clocksource.read`.
[Report](../../experiments/sc-static-calls/CORE-TYPE-FLOW-20261010.md),
[CSV](../../experiments/sc-static-calls/core-type-flow-20261010.csv), raw
`results/sc-guarded-objects-20261010.tar.gz`.

Four scoped C++ call queries agree; no product change, KVM execution or admission
gain occurred. APIC still has unassociated updates/unknown writes and clock read
still has unknown writes. Recovering firmware field identity cannot clear those
separate source-effect obligations. [Same prerequisite report](../../experiments/sc-static-calls/CORE-TYPE-FLOW-20261010.md).

## Root cause

The retained query establishes the lost field at a nominally distinct pointer
merge, despite equal storage. It does not prove the records are interchangeable
callable types, identify every producer or establish a general merge repair.
Treating layout equality as permission to select one producer history would
be an unsupported inference, not a measured current compiler behavior.

## Options and trade-offs

Choosing one layout-equivalent input is small and may recover a field name,
but can lose source targets and call-type distinctions. Following every input's
actual type and producers preserves both paths at analysis effort; closing the
result still needs complete stores, registrations and source writes. Keeping
the set open costs admission progress while preserving Linux calls and static
safety. Casting to an integer callback or runtime fallback would evade the
contract and conflicts with [Design typed calls/P2/P3/P4](../design.md). No stock
budget or runtime performance result is measured by the host query.

## Decision and rule location

SC adds no identity-merging rule. [Function-pointer idiom](../idioms/function-pointer-calls.md)
and [Design Components](../design.md) require closed source-derived target sets
with the actual BTF prototype; the report retains both firmware identity and
APIC/clock effect prerequisites as open.

## Notice it early

For each pointer-merge input, record its actual BTF type, full storage graph,
callable field and producer paths separately. Use a control whose field survives
alongside the lost-field case, and retain unrelated open effects before
predicting an admission gain. The four recorded queries provide that host scope.

## Related lessons

[Canonical global ambiguity](canonical-global-btf-ambiguity.md),
[cloned debug identity](cloned-debug-prototype-identity.md),
[write-site publication](field-binding-write-site-publication.md).

## Retaining the actual read alternatives

The [read-alternatives repair](../../experiments/sc-static-calls/READ-ALTERNATIVES-20261010.md)
now retains both actual `fwnode_operations` fields at each firmware call.
Reads union their producers and require compatible callback prototypes; the
single-record pointer and write analyses are unchanged. Two existing compiler
controls distinguish a complete compatible union from an incompatible callback
contract, and refuse an unknown merge input or an out-of-record address.
Unsupported dispatch representation remains explicitly unresolved. The fourth,
clock-source query is unchanged. The adjacent CSV and
`results/sc-read-alternatives-20261010.tar.gz` retain these scoped checks;
unknown writers remain open, with no WK acceptance or KVM execution claimed.

## A shared dispatch still needs every source field

The following [dispatch repair](../../experiments/sc-static-calls/MERGE-DISPATCH-20261010.md)
extends lowering to compatible field alternatives. The previous lowerer
rejected a closed three-target call because it required one source field.
Both fields now retain their own contracts and producers, encode the same
function identities and record the shared dispatcher and reader in their
publication entries. No nominal identity is merged.

An existing compiler control compares the committed single-field lowerer
with this rule. A raw pointer-order observer on just one input blocks both
fields at the representation fixed point; an incompatible prototype remains
unresolved. Encoding only the other input would change the meaning of the
merged load. Unknown source inputs and out-of-record reads remain refused.
The report's adjacent CSV and `results/sc-merge-dispatch-20261010.tar.gz`
retain these compiler checks. The canonical firmware fields still have
unknown writers; WK acceptance and KVM differential execution are pending.
