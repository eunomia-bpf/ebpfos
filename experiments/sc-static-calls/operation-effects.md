# Operation memory effects

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Consume complete fixed-word operation footprints in target analysis | Withheld; no established gain in current WK preparation | Ten C++ BTF lookups and saved preparation log; no KVM |

Canonical BTF has `atomic32`/`atomic64` descriptors, but none of the eight
local AND/OR descriptors queried. WK `035509` lowered zero GS arithmetic,
local-bit or frame-address sites before target analysis. These checks do not
establish applicability of the candidate to other operations. No image pass,
compiler-plugin build, admission or execution was performed.

The source review also found that a faulting MOV call has a memory address
and a separate status pointer, while `ebpfos.koperation.memory` describes
only the memory operand. That annotation is not a complete call effect.
[Lesson](../../archive/lessons/operand-footprint-not-call-effects.md).
All four product edits were withdrawn; APIC and clock remain open.

Raw: `results/sc-operation-effects-20261010/` (`withdrawn.patch`,
`descriptors.cpp`, `descriptors.csv`, `saved-preparation.log`, `compiler.txt`,
`command.json`), retained as `results/sc-operation-effects-20261010.tar.gz`
after publication. [Thirteen key facts](operation-effects-20261010.csv).
