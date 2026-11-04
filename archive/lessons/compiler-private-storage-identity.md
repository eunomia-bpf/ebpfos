# Linking entries collided on compiler-private storage names

Two independently generated entry wrappers can legitimately have different private maps with the same spelling. Linking by symbol name alone can reject them or merge state that must remain distinct; blindly renaming shared Linux globals causes the opposite error.

## What happened

On 2026-10-05 [48b96e0a](https://github.com/eunomia-bpf/ebpfos/commit/48b96e0a) and [LK's private storage record](../history/toolchain-before-end-state/lk-native-routes/STATUS.md) report two pointer entries colliding on `ebpfos_result`. The publisher marked compiler-private storage with the source entry's identity; C++ assembly renamed only that storage and its BTF variables, retaining pointees and relocation kinds. The two-entry host control moved from duplicate-state refusal to one opened object, two entries and two maps, with 16-byte and 24-byte pointees retained. Reversed inputs produced identical bitcode. A separate one-source pointer oracle passed 4,000 comparisons in KVM; that did not demonstrate execution of the two-entry fixture. Raw: `results/lk-private-storage-20261005/`.

## Root cause

Inference: the generated name encoded a role but did not encode its owning entry. The linker lacked the distinction between wrapper-local state and source-wide shared storage.

## Options and trade-offs

Rejecting all same-name globals is conservative but obstructs legitimate composition. Renaming all globals can break Linux sharing and alias identity. Marking compiler-private state in IR adds publisher/linker work and keeps real native writable globals bound once. It has no demonstrated per-call speed effect; additional maps consume storage. The durable distinction fits [Design one typed memory, Compilation and component grouping](../../docs/design.md); the historical native return channels themselves are excluded there.

## Decision and rule location

The generic assembler distinguished marked private storage. [Design Data stays where it is](../../docs/design.md) governs source object identity; Not part of the design retires native argument/result bridges. The observed wrapper collision was repaired, without establishing general component state publication.

## Notice it early

Link two independently generated entries with different initialized data and pointee types. Check each relocation and loaded value, and reverse input order; object-open success alone cannot prove correct state identity.

## Related lessons

[Shared-state extraction](shared-state-extraction.md), [map section relocations](map-section-relocations.md), [BTF storage extent](btf-storage-extent.md).
