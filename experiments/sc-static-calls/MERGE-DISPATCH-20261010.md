# SC: dispatch across callback field alternatives

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Dispatch over the compatible target union of every source field; encode all producers and publish the dispatcher with each field | Pending WK; the existing three-target compiler control changes from unresolved to direct dispatch | Existing C++ compiler controls; KVM not run |
| A raw address observer on one input blocks every field sharing the load; mismatched prototypes remain open | 0 claimed; refusal controls pass | Compiler diagnostics only |

The firmware hub blocks **1,180 core / 13,680 image roots** in the completed
[WK ranking](priority-110731.csv). Its three recovered calls read two actual
ops-table fields. This rule supplies their missing dispatch representation
when both producer sets close. Each field keeps its prototype, writers,
initializer owners, readers and shared dispatcher in the binding table.
Unknown writers still keep the canonical calls open. BPF callbacks, APIC
read and clock read remain the leading target-set barriers.

LLVM 18.1.3; the committed lowerer is compared against the new rule using
existing source controls, with unchanged discovery. The existing indirect-call
compiler suite passes; BPF code generation emits **366 instructions, zero
CALLX opcodes** for the existing compatible control module. This is a host
code-generation check, without stock admission or execution. No canonical image pass,
new closure fixture or KVM run. Acceptance awaits WK's next snapshot and a
differential execution; no admission gain is predicted here.

[Key data](merge-dispatch-20261010.csv). Raw:
`results/sc-merge-dispatch-20261010.tar.gz` (paired control reports, compiler
logs, source controls, baseline lowerer, commands and scoped checks).
