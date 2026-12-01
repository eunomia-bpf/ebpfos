# An ops table's folded LLVM type name selected the wrong BTF layout

Whole-program LLVM type folding can leave an ops table with a provisional record name. A matching BTF name does not establish that the table's occupied callback slots implement that source layout or justify its typed registration and owner assignment.

## What happened

On October 4 at 12:21 UTC, 9280f590 replaced nominal table-name lookup with corroboration from indexed callback BTF signatures. The whole status records 533 prior assignments withheld, 16 added and 212 owners changed. The resulting census had 499 assigned tables, only 275 corroborated BTF versions, and 2,121 unassigned/tied tables. Raw: results/m3-component-ops-btf-slots-20261004/comparison.json. The host control deliberately names a valid table struct.wrong_alias and recovers state_ops from its actual slots; an unsupported slot remains without a claimed BTF version. Later README versions distinguish field-based disambiguation (0fac0591) and the restricted nominal fallback for BTF void-pointer callback slots (100beaa0). These are type/assignment diagnostics, not stock admission or complete source identity proofs. [Whole initial status](https://github.com/eunomia-bpf/ebpfos/blob/9280f590/experiments/m3-components/STATUS.md), [source repair and wrong-alias control](https://github.com/eunomia-bpf/ebpfos/commit/9280f590), [binding-field refinement](https://github.com/eunomia-bpf/ebpfos/blob/0fac0591/experiments/m3-components/README.md), [restricted nominal fallback](https://github.com/eunomia-bpf/ebpfos/blob/100beaa0/experiments/m3-components/README.md).

## Root cause

The old ops_interface stripped struct. from the IR name and selected that BTF type/version; typed_store then used the same name as its pointer target. The repair checks the available callback signatures and slot positions before reporting a source table layout. Inference: a compiler representation name was mistaken for preserved source identity. Callback agreement narrows the candidates but can leave several identical layouts, so later binding-field evidence and explicit unknowns remained necessary. [Whole initial status](https://github.com/eunomia-bpf/ebpfos/blob/9280f590/experiments/m3-components/STATUS.md), [source repair and wrong-alias control](https://github.com/eunomia-bpf/ebpfos/commit/9280f590), [binding-field refinement](https://github.com/eunomia-bpf/ebpfos/blob/0fac0591/experiments/m3-components/README.md), [restricted nominal fallback](https://github.com/eunomia-bpf/ebpfos/blob/100beaa0/experiments/m3-components/README.md).

## Options and trade-offs

Trusting a name is cheap but can fabricate typed registrations after folding. Requiring every available callback contract to agree costs BTF/slot analysis and reduces apparent coverage while preserving actual Linux call ABI. An exact typed binding field can disambiguate compatible layouts at further analysis effort; missing/conflicting evidence must stay unresolved. The later nominal fallback required pointer slots and at least one exact typed callback, rather than declaring every void-pointer slot typed. Neither structural slot matching nor a chosen candidate proves exclusive ownership, layout meaning, pointer authority or stock admission. Today's [Design Types and layouts and Components, data and versions](../../docs/design.md) requires actual source contracts through C++/LLVM and libbpf. No runtime performance comparison was measured. [Whole initial status](https://github.com/eunomia-bpf/ebpfos/blob/9280f590/experiments/m3-components/STATUS.md), [source repair and wrong-alias control](https://github.com/eunomia-bpf/ebpfos/commit/9280f590), [binding-field refinement](https://github.com/eunomia-bpf/ebpfos/blob/0fac0591/experiments/m3-components/README.md), [restricted nominal fallback](https://github.com/eunomia-bpf/ebpfos/blob/100beaa0/experiments/m3-components/README.md).

## Decision and rule location

Historical discovery withheld uncorroborated BTF table versions and recorded the evidence used to resolve candidates. [Design Types and layouts](../../docs/design.md) owns source type identity and full shared-layout users; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns C++ product analysis and unchanged stock verification. The inspected nominal lookup defect was repaired; general folded source identity and exclusive provider ownership remain open. [Whole initial status](https://github.com/eunomia-bpf/ebpfos/blob/9280f590/experiments/m3-components/STATUS.md), [source repair and wrong-alias control](https://github.com/eunomia-bpf/ebpfos/commit/9280f590), [binding-field refinement](https://github.com/eunomia-bpf/ebpfos/blob/0fac0591/experiments/m3-components/README.md), [restricted nominal fallback](https://github.com/eunomia-bpf/ebpfos/blob/100beaa0/experiments/m3-components/README.md).

## Recurrence: 8250 entry holders (2026-10-15)

The first RT entry planner repeated this error: three pointer slots of
`univ8250_driver_ops` acquired timer-related names from an identically shaped
folded LLVM struct. Matching all offsets and total size still selected the
wrong meaning. The repair starts from a unique image BTF variable and carries
its type through the aggregate, rather than looking up the LLVM struct name.
Missing or ambiguous variables and mismatched layouts retain numeric slots.
The host regression gives that real variable a misleading LLVM struct name;
its fields remain `setup_irq`, `release_irq` and `setup_timer`. This names
holders; it grants no callback argument authority or publication permission.
[RT analysis](../archive/experiments/rt-component-runtime/module-8250/analysis.md)
cites the interrupted initial output and final plan. The KVM part independently
tests unpublished candidate cleanup, not source execution through these slots.

## Notice it early

Give a table a misleading folded IR name, one matching typed callback and one conflicting or unknown slot. Inspect all occupied positions and actual BTF prototypes, then supply conflicting binding fields. Keep an untyped candidate explicitly untyped rather than copying a plausible version from its nominal name. [Whole initial status](https://github.com/eunomia-bpf/ebpfos/blob/9280f590/experiments/m3-components/STATUS.md), [source repair and wrong-alias control](https://github.com/eunomia-bpf/ebpfos/commit/9280f590), [binding-field refinement](https://github.com/eunomia-bpf/ebpfos/blob/0fac0591/experiments/m3-components/README.md), [restricted nominal fallback](https://github.com/eunomia-bpf/ebpfos/blob/100beaa0/experiments/m3-components/README.md).
