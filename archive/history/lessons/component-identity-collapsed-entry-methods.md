# Component identity was mistaken for entry-method identity

One component can export several entry methods. Checking uniqueness by component identity alone rejects that valid shape, and indexing edges by the same key loses the distinction between the entries. The September runtime reader repaired both operations to use the component and method together. This is the concrete source defect in [55181b28](https://github.com/eunomia-bpf/ebpfos/commit/55181b287b650821189584d464a61a010bfec6c2); it does not establish that either entry passed the verifier.

## What happened

On 2026-09-23 at 08:42 UTC, [55181b28](https://github.com/eunomia-bpf/ebpfos/commit/55181b287b650821189584d464a61a010bfec6c2) replaced the entry-set reader's unique component-ID set with unique `(component_identity, method_id)` pairs, retaining the separate unique-role check. The continuation reader also keyed destinations and reached-entry accounting by that pair. Previously its dictionary and reached set used the component identity alone, and it refused repeated components. The complete two-file patch has only its title as a body, with no failing package, results directory or executed verdict.

The whole [historical runtime fixture](https://github.com/eunomia-bpf/ebpfos/blob/55181b287b650821189584d464a61a010bfec6c2/tests/target-source-closure/test_target_successor_runtime.py) writes synthetic artifacts and two-instruction requests with manually constructed binding reports. Its new positive case gives two different methods the same component identity and requires two resolved entries; its negative repeats the same component/method pair. The edge case directs a crossing to the second method and requires reachability `[False, True]` even though both entries share a component. These authored host assertions distinguish the keys, without independently loading or verifying the synthetic members. The contemporary whole [component model](https://github.com/eunomia-bpf/ebpfos/blob/55181b287b650821189584d464a61a010bfec6c2/docs/component-model.md) already described a component as a package of one or more independently loaded programs; that historical model did not justify a one-entry restriction.

## Root cause

Inference from the [old key sets and replacement](https://github.com/eunomia-bpf/ebpfos/commit/55181b287b650821189584d464a61a010bfec6c2): grouping identity was being used where a callable entry needed its own identity. Rejecting duplicate components hid the collision instead of representing both methods. Merely removing the refusal would still leave the old dictionary/reachability key unable to distinguish their destinations. The fixture's second-method edge targets exactly this distinction; it does not prove closure completeness, ownership or epoch safety.

## Options and trade-offs

Giving every method a separate component avoids the collision cheaply but changes grouping and complicates shared state and package publication. Allowing repeated component IDs while retaining single-key lookup can select the wrong method or report another method reached. Using the component/method pair preserves those distinctions with small lookup/reporting work; actual prototypes and source targets still need verification. These alternatives are inferred from [55181b28](https://github.com/eunomia-bpf/ebpfos/commit/55181b287b650821189584d464a61a010bfec6c2). They change no Linux operation or stock verifier rule, and no performance comparison was recorded. Today's [component grouping and loading design](../../../docs/design.md) groups functions for convenience and binds actual typed exports; the old serialized method IDs are historical implementation details, not a prescribed product ABI.

## Decision and rule location

The [historical reader](https://github.com/eunomia-bpf/ebpfos/blob/55181b287b650821189584d464a61a010bfec6c2/tools/component-gen/target_successor_runtime.py) adopted pair keys for uniqueness, edge selection and reached-entry accounting. That local defect is repaired in the archive. [Design Components, data and versions](../../../docs/design.md) owns today's typed entries and component grouping; [CONTRIBUTING.md](../../../CONTRIBUTING.md) requires honest admission and execution claims. Complete compiled linking and replacement remain open, with no new admission inferred from these metadata assertions.

## Notice it early

Use two distinct entries in one component, target only the second, and check that the first remains reported as unreached. Then repeat the same entry and require a duplicate refusal. Keep role, component, callable entry and actual loaded-program identities separate in diagnostics. These are the discriminating controls in the [September fixture](https://github.com/eunomia-bpf/ebpfos/blob/55181b287b650821189584d464a61a010bfec6c2/tests/target-source-closure/test_target_successor_runtime.py), not claimed executions here.
