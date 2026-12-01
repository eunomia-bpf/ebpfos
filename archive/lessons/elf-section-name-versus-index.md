# ELF section names were used as relocation identities

An ELF object's section names are descriptions, while relocations identify sections by their indices. A linker that rebuilds relocation targets from a name dictionary can either reject a valid object with repeated names or select the wrong section. The September repair establishes this parser assumption; it supplies no named misbound execution. [e671d1a8](https://github.com/eunomia-bpf/ebpfos/commit/e671d1a8786a0a1ad7947a1f61ee44f58988df47).

## What happened

On 2026-09-21 [e671d1a8](https://github.com/eunomia-bpf/ebpfos/commit/e671d1a8786a0a1ad7947a1f61ee44f58988df47) changed the retired successor-object reader to allow duplicate section names. Previously it built `section_indices` by name and explicitly refused duplicates. The shared ELF parser began carrying both the relocation-table index and its `target_section_index`, taken from the relocation section's `info` field. The object reader then used that index, checking its range and corresponding name instead of reconstructing it through the dictionary. These are direct source changes, not a claimed fresh host test, KVM run or stock admission. The commit names no failing duplicate-section object or raw result path.

## Root cause

The reader treated the printable name as the unique section identity and omitted the indexed target already present in the ELF record. Inference: allowing repeated names without first retaining the index would have made the old name-based selection ambiguous. This is distinct from [ignored explicit relocations](explicit-relocations.md) and [map relocation representation](map-section-relocations.md), which lose different source facts. [September parser and reader](https://github.com/eunomia-bpf/ebpfos/commit/e671d1a8786a0a1ad7947a1f61ee44f58988df47).

## Options and trade-offs

Rejecting all duplicate names costs little implementation effort but excludes otherwise representable compiler output. Choosing the first or last matching name is easy and cannot establish the intended target. Retaining the actual section and symbol-table indices preserves source identity at small parser/linker cost; range checks address the real reference, while a unique-name gate would preserve the old restriction. Neither a well-formed ELF record nor correct relocation identity supplies pointer authority or stock verifier acceptance. Today's C++ compiler and linker must preserve the original section, symbol and addend semantics without reviving the Python image generator or patching BPF bytecode to conceal structure. No runtime performance comparison was recorded. [Historical repair](https://github.com/eunomia-bpf/ebpfos/commit/e671d1a8786a0a1ad7947a1f61ee44f58988df47); [design Compilation](../../docs/design.md).

## Decision and rule location

The old reader retained indexed relocation targets and stopped requiring unique names. [Design Compilation and loading/linking](../../docs/design.md) own faithful source section and call binding; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest compiler identities and failures. The historical parser defect was repaired; a duplicate-section execution control remains unrecorded in this evidence.

## Notice it early

Inspect relocation section `info` and symbol-table indices, rather than comparing names alone. A fixture with two identically named sections, distinct contents and a relocation to each is an available unexecuted control for this patch; confirm both actual bindings before calling the ambiguity solved in execution. [Indexed-target repair](https://github.com/eunomia-bpf/ebpfos/commit/e671d1a8786a0a1ad7947a1f61ee44f58988df47).
