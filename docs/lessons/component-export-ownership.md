# Private membership was mistaken for an exported implementation

A component containing a function body does not necessarily export that function. Treating every private copy as a callable provider creates false ambiguous bindings and confuses implementation membership with a checked public interface.

## What happened

On 2026-10-05 [0203f9c3](https://github.com/eunomia-bpf/ebpfos/commit/0203f9c3) repaired a C++ planner fixture where a private copy caused `ambiguous_export_owner` although only one component exported `foo`. The corrected plan resolved both imports to that exporter while keeping overlapping membership visibly ambiguous. Missing/private-only exports, real multiple exports and BTF/type-version mismatches still refused. Selected packages also needed the actual callable entry symbol. The complete [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md#resolve-exports-separately-from-membership-2026-10-05) records unchanged full-manifest counts because that historical manifest exported every member; the host repair supplied no new KVM load, admission, execution or timing. Raw: `results/lk-cpp-export-owners-20261005/`.

## Root cause

The report identifies one index serving both membership and export resolution. Inference: presence of a source body was allowed to stand in for availability of a callable boundary.

## Options and trade-offs

Exporting every member simplifies discovery but increases interfaces and does not establish independent global verification or field ownership. Binding only explicit checked exports costs planner work and preserves private source implementation choices. Copying a fixed definition can retain direct calls and caller facts, with code/verification duplication; replaceable calls need a real compatible compiled target and correct retirement. A prospective manifest does not prove that target is installed. Today's compiled linker can retain direct bound calls without reviving native handle stubs; placement cost needs measurement.

## Decision and rule location

The planner separated explicit export lookup from membership/ownership reporting. [Design Components and Loading and linking](../design.md) own typed exports and actual compiled bindings. [AGENTS.md](../../AGENTS.md) prevents a plan from being reported as execution or authority.

## Notice it early

Put one exported implementation and one private copy in a collection. Inspect which owns the callable export, and test a private-only target separately. Count membership ambiguity independently from export ambiguity.
