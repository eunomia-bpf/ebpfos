# Read-only instruction snapshots

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve complete read-only effects of lowered frame/return-address queries before image call discovery | Unmeasured; APIC/clock remain open | Not run; both compiler suites and 53 callback controls pass |

WK `222602` records 704 false writer candidates in 419 functions, including
225 frozen CORE image members. The paired C++ check materializes twelve
of those core functions, including scheduling, allocation and interrupt work.
It removes exactly sixteen false writes: unknown writes **59 → 43**.
Every other writer row, instruction, descriptor ID, clobber and LLVM memory
attribute is unchanged. Both modules verify; 108 frame-address checks pass.
Snapshots still return raw bits and grant no memory capability. Missing or
malformed summaries, extra arguments and operand bundles retain unknown effects.

Unlike inline lifting, this lowering runs before WK image binding discovery.
Other writers and key updates still keep APIC/clock open, so this rule alone
predicts no closed-binding gain. WK `222602` has 2,958 own-body admissions /
2,737 complete closures; overlapping APIC/clock ranks are 9,314/9,310.
The next WK run determines admission; separate differential execution is pending.

[Key CSV](frame-effects-20261011.csv). Raw:
`results/sc-frame-effects-20261011.tar.gz` (frozen paired sources, scoped queries,
saved WK rows, actual source descriptors, compiler/control logs, initial failed
byte-equality checks and text comparisons, final assertions and build outputs).
Canonical IR/BTF/images are read in place; no full-image batch or closure fixture.
