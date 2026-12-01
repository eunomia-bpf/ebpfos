# Private membership was mistaken for an exported implementation

A component containing a function body does not necessarily export that function. Treating every private copy as a callable provider creates false ambiguous bindings and confuses implementation membership with a checked public interface.

## What happened

On 2026-10-05 [0203f9c3](https://github.com/eunomia-bpf/ebpfos/commit/0203f9c3) repaired a C++ planner fixture where a private copy caused `ambiguous_export_owner` although only one component exported `foo`. The corrected plan resolved both imports to that exporter while keeping overlapping membership visibly ambiguous. Missing/private-only exports, real multiple exports and BTF/type-version mismatches still refused. Selected packages also needed the actual callable entry symbol. The complete [LK status](../history/toolchain-before-end-state/lk-native-routes/STATUS.md#resolve-exports-separately-from-membership-2026-10-05) records unchanged full-manifest counts because that historical manifest exported every member; the host repair supplied no new KVM load, admission, execution or timing. Raw: `results/lk-cpp-export-owners-20261005/`.

An earlier October 4 form of the same membership/export confusion was repaired by [1fa79546](https://github.com/eunomia-bpf/ebpfos/commit/1fa79546). The [whole entry-separation record](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members) identifies `is_mergeable_anon_vma` as a local helper called only by the two selected VMA callers. Its unused standalone export entry was removed; the object kept three source members and two entry programs. `members.tsv` retained every member's policy, while `entries.tsv` identified published entries. Four-vCPU KVM retained 5/5 selected linked source admissions/executions, with one global and four static members, and reduced active component programs from 25 to 24. The helper still had two loaded JIT copies totaling 1,243 bytes, with four left-entry calls and one right-entry call per phase. Zero counted source native imports/fallbacks and equal 32-byte BusyBox output were reported; no composed-count gain was claimed. Raw: `results/lk-entries-20261004/{r-composed,copy-kvm-clock,dynamic-regression}/`.

## Root cause

The report identifies one index serving both membership and export resolution. Inference: presence of a source body was allowed to stand in for availability of a callable boundary.

The [October 4 report](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members) distinguishes an internal source member from a published entry. Inference: treating every retained body as an externally callable implementation introduced an unused entry and an extra loaded copy, even though both callers already contained the helper.

## Options and trade-offs

Exporting every member simplifies discovery but increases interfaces and does not establish independent global verification or field ownership. Binding only explicit checked exports costs planner work and preserves private source implementation choices. Copying a fixed definition can retain direct calls and caller facts, with code/verification duplication; replaceable calls need a real compatible compiled target and correct retirement. A prospective manifest does not prove that target is installed. Today's compiled linker can retain direct bound calls without reviving native handle stubs; placement cost needs measurement.

A standalone entry for every member simplifies enumeration but adds unused programs and potentially loaded copies. Deriving entries from whole-IR linkage, address-taking and outside callers, or consuming explicit planned exports, takes analysis and retains real callbacks and outside-called local functions. Removing an entry must preserve its internal body, member verification policy and legacy-provider exclusion; it is no license to omit rejected source members. The [measured correction](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members) retained two helper copies rather than establishing general shared storage. It changed program/copy accounting without a new source-admission gain. This matches today's [one program per entry, members as subprograms](../../docs/design.md); direct compiled sharing and its performance still require their own evidence.

## Decision and rule location

The planner separated explicit export lookup from membership/ownership reporting. [Design Components and Loading and linking](../../docs/design.md) own typed exports and actual compiled bindings. [CONTRIBUTING.md](../../CONTRIBUTING.md) prevents a plan from being reported as execution or authority.

The [repair](https://github.com/eunomia-bpf/ebpfos/commit/1fa79546) separated entry and member metadata, checked internal members too, and excluded all selected members from legacy providers. [Design Loading and linking](../../docs/design.md) owns the current entry/subprogram distinction; historical route publication is retired.

## Notice it early

Put one exported implementation and one private copy in a collection. Inspect which owns the callable export, and test a private-only target separately. Count membership ambiguity independently from export ambiguity.

Include a local helper reached by two entries, a callback and an outside-called local function. Require entries for actual external calls while retaining the helper as an internal member; inspect loaded copies and source execution separately. [Entry-discovery controls and guest counts](https://github.com/eunomia-bpf/ebpfos/blob/1fa79546/experiments/lk-component-linker/STATUS.md#entries-separated-from-internal-members).
