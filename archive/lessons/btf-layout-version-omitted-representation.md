# Type versions omitted layout and field-contract facts

A layout version can stay unchanged even though the representation used by compiled code changes, if its input describes a named embedded record only by name, an integer only by storage size, or callbacks/enums without their full contracts. Hashing an incomplete description cannot establish layout compatibility.

## What happened

On October 4, 50c379fc replaced the discovery generator's nominal description of an embedded named struct/union with its member layout. Its committed host fixture changes a child's field name without changing its size: the containing value's version must change, while a pointer-containing record's representation remains unchanged and the pointee is versioned separately. At 10:52 UTC, d61dcd03 also included BTF integer bit offset and width in discovery and migration shapes. Its migration fixture changes a retained integer's bit width to 32 and requires refusal instead of copying it as the old field. These are inspected source/control repairs, not observed guest corruption. The evolving eventfd report records changed generated versions; its staged KVM read/abort result does not establish a complete version-changing provider replacement. Raw historical trial: `results/m3-component-version-20261004/`. [Embedded-layout repair](https://github.com/eunomia-bpf/ebpfos/commit/50c379fc), [integer-layout repair](https://github.com/eunomia-bpf/ebpfos/commit/d61dcd03), [whole contemporary design of the type shapes](https://github.com/eunomia-bpf/ebpfos/blob/d61dcd03/experiments/m3-components/README.md).

Earlier on October 4 at 09:57 UTC, [ab0a90f9](https://github.com/eunomia-bpf/ebpfos/commit/ab0a90f9) also included enum names/values/encoding in discovery and migration shapes, and recursively compared function-pointer prototypes in migration. Its [whole status](https://github.com/eunomia-bpf/ebpfos/blob/ab0a90f9/experiments/m3-components/STATUS.md) records 225 corrected canonical struct versions with unchanged component counts. Raw: results/m3-component-discovery-20261004/enum-version-diff.tsv. The source controls accept a parameter-name-only rename, refuse a changed callback argument type, and distinguish enum ACTIVE=1 from ACTIVE=2 at equal storage size. These are inspected host compatibility controls, not observed guest corruption or full provider migration.

## Root cause

The old embedded shape returned only the named record identity; the integer shape retained size/encoding while omitting its bit range. Inference: hashing those descriptions hid same-size representation changes. This is a version-description omission, distinct from the unsigned-enum substring parsing error and later lost pointer tags. [Embedded-layout repair](https://github.com/eunomia-bpf/ebpfos/commit/50c379fc), [integer-layout repair](https://github.com/eunomia-bpf/ebpfos/commit/d61dcd03), [whole contemporary design of the type shapes](https://github.com/eunomia-bpf/ebpfos/blob/d61dcd03/experiments/m3-components/README.md).

The [old migration description](https://github.com/eunomia-bpf/ebpfos/commit/ab0a90f9) described a pointer target by kind/name, making unnamed callback prototypes indistinguishable; enums likewise lacked their enumerators in the type shape. Inference: equal storage size was conflated with equal field contract. This omission differs from [misparsed integer signedness](btf-integer-encoding.md).

## Options and trade-offs

Nominal names and total sizes are cheap to compare but miss embedded changes. Including actual inline member layouts and integer bit ranges costs recursive type analysis and correctly changes affected container versions. Recursively embedding every named pointee in its owner's representation can spread version changes through recursive graphs; the historical choice kept named pointees separately versioned and tracked actual dereference users. That choice requires complete type-user and interface checks; an unchanged pointer field is no proof that its target's layout stayed compatible. Today's C++/libbpf implementation must preserve the actual Linux representation and jointly migrate/publish changed type users under unchanged stock checks. The retired Python generator is evidence only. No admission gain or performance result was isolated. [Embedded-layout repair](https://github.com/eunomia-bpf/ebpfos/commit/50c379fc), [integer-layout repair](https://github.com/eunomia-bpf/ebpfos/commit/d61dcd03), [whole contemporary design of the type shapes](https://github.com/eunomia-bpf/ebpfos/blob/d61dcd03/experiments/m3-components/README.md).

Nominal pointer kinds and enum storage widths are cheap but miss changed Linux method signatures and enum meanings. Recursive callable types and full enum values add type-analysis work and conservatively refuse incompatible copying. Parameter spelling does not change the call ABI, so the [chosen comparison](https://github.com/eunomia-bpf/ebpfos/commit/ab0a90f9) omits it while preserving argument/return types and qualifiers. Refusing every rename would reduce valid migration coverage; copying any same-width field would lose semantic fidelity. Accurate compatibility descriptions support today's [shared-layout users and typed imports](../../docs/design.md), but cannot prove the migration's abstract-state meaning or supply stock pointer authority. No performance or admission gain was measured.

## Decision and rule location

The generator and migration comparison included the omitted representation facts. [Design type versions and one live shared layout](../../docs/design.md) owns the current full BTF-layout contract and joint user publication. Structural versions still do not prove abstract-state meaning; [state-layout-versus-meaning](state-layout-versus-meaning.md) records that separate obligation. General compiled layout migration remains open. [Embedded-layout repair](https://github.com/eunomia-bpf/ebpfos/commit/50c379fc), [integer-layout repair](https://github.com/eunomia-bpf/ebpfos/commit/d61dcd03), [whole contemporary design of the type shapes](https://github.com/eunomia-bpf/ebpfos/blob/d61dcd03/experiments/m3-components/README.md).

The [field comparison](https://github.com/eunomia-bpf/ebpfos/commit/ab0a90f9) includes enum values and real callback types while allowing argument-name changes. [Design Types and layouts and Safety](../../docs/design.md) owns exact type contracts and abstract-state preservation; complete compiled migration remains open.

## Notice it early

Change a child's fields at equal total size and change an integer's bit width/offset at equal storage size. Require the appropriate versions or compatibility verdicts to change. Keep pointer representation tests separate from tests of actual pointee users, and distinguish host type controls from a guest replacement. [Embedded-layout repair](https://github.com/eunomia-bpf/ebpfos/commit/50c379fc), [integer-layout repair](https://github.com/eunomia-bpf/ebpfos/commit/d61dcd03), [whole contemporary design of the type shapes](https://github.com/eunomia-bpf/ebpfos/blob/d61dcd03/experiments/m3-components/README.md).

Change an enum value or callback argument at equal storage size, then rename only a callback parameter. Require the first two compatibility descriptions to differ and the spelling-only change to remain compatible. Test actual BTF function-pointer nodes rather than just their anonymous names. [Original controls](https://github.com/eunomia-bpf/ebpfos/blob/ab0a90f9/tools/componentizer/migrate/test_version_gen.py).

## Forward pointer declarations, October 14

The [fair-scheduler component analysis and CSVs](../archive/experiments/rt-component-runtime/fair-group-analysis.md)
record the opposite representation error. The original provider emitted
forward declarations for pointer targets inside `cfs_rq`; its caller emitted
complete records. The common C++ BTF model described the former as `fwd`
and the latter as `struct`, so separate-object linking refused an unchanged
runqueue before KVM. `nominal()` now uses the same named struct/union identity
for either declaration form. Complete embedded layouts, pointer tags and
callable contracts remain part of their existing comparisons. A forward
declaration supplies no exported complete layout or pointer authority.

Five actual Clang BTF fixtures compare incomplete/complete/changed pointees,
struct/union kinds and an RCU tag. Changing a named pointee's fields leaves
the containing pointer representation unchanged; its actual users still need
the separately checked pointee layout. Raw focused diagnostics and the host
regression are retained in `results/rt-fair-selection-20261014-01/`; the first
refused link is in `results/rt-fair-group-20261014-01/`. This normalization is
not evidence of compatible pointee migration or discovery of all its users.
