# Frozen pointer target sets

| Rule | Functions newly admitted | Differential test |
|---|---:|---|
| Require a defined operand before retaining a frozen pointer’s callable, key, object or storage domain | 0 claimed; safety repair, WK pending | Old compiler fails the new pointer control; repaired compiler controls and both suites pass; no KVM |

LLVM pointer freezes can select an address outside their operand’s known
producers when that operand is poison or undefined. The C++ analysis now
retains the known producers and an open set, including nested selections.
The same check prevents a frozen pointer from inheriting a native field
identity or excluding callback writes. Proven defined operands and constant
actual arguments retain finite sets. Existing positive controls now state
their defined-input contracts; an unqualified loaded CPU pointer stays open.
The initial storage control accidentally selected callback storage as its
positive data case; the corrected control uses the existing data counter.
All failed checks and subsequent source-contract corrections are retained.

The scoped query reads canonical IR/BTF in place and materializes only six
leading clock, panic, update and tracepoint bodies: all have **zero freezes**,
remain unchanged and pass LLVM verification. No gain is predicted for these
bodies. Saved CORE/image ranks remain clock **1,491 / 14,389**, APIC read
**1,485 / 14,368**; WK `145603` has no SC admission loss. APIC/clock remain
open, and WK alone measures the next full admission/closure delta.

[Key CSV](pointer-freezes-20261011.csv). Raw:
`results/sc-pointer-freeze-20261011.tar.gz`, including frozen compiler sources,
baseline refusal, corrected controls, scoped query and logs. LLVM/Clang
18.1.3; source baseline `0d4c1df1bc9e`. No whole-image run or execution.
