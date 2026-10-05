# Unified cohort: integer aggregate ABI (M3, 2026-10-05)

R's first unified build records `choose_new_asid` as a BTF signature failure.
The native BTF return is a four-byte `new_asid` with a 16-bit `asid` and
one-bit `need_flush`; LLVM's matching native definition returns `i32`.
The previous route parser discarded the BTF member widths, so those two
members appeared to overlap as full-width integers.

## Generic change

The BTF parser retains member bitfield widths separately, preserving existing
member tuples. Small integer-only structs can use a single integer register
when BTF gives nonoverlapping, in-bounds member spans, ordinary fields are
naturally aligned, and integer storage covers the reported allocation size.
Qualifiers and typedefs are resolved. Mixed pointer/float aggregates, unknown
or malformed bit widths, overlap, excessive padding, unaligned ordinary fields
and larger aggregate layouts remain rejected. The real entry still checks
its complete lowered source prototype. No verifier rule or budget changes.

This ABI spelling does not change the BTF layout, remove its field names or
widths, or grant field-write authority. Type versions retain their original
BTF layouts; ambiguous field owners remain unselected.

## Measured result

The rerun derives its affected functions automatically by comparing full
1,031-function BTF outcomes before/after. It uses R's current image BTF and
then runs R's `prepare()` and `finish()` on the changed function's exact split
unit, existing configured compiler passes and native symbol map.

| Diagnostic stage | Before | After |
| --- | ---: | ---: |
| BTF signatures resolved | 1,016 | 1,017 |
| BTF signature failures | 15 | 14 |
| Real entry prepared for this change | 0 | 1 |
| BPF object emitted for this change | 0 | 1 |
| Unified end-to-end running | unmeasured | unmeasured |

`choose_new_asid` passes source ABI checks and emits its real-entry BPF object.
The earlier wrapper/alias change plus this step move BTF signatures from
1,012 to 1,017 and produce two objects among five newly prepared entries;
three still fail later in the pipeline. These are host diagnostics, not
verifier admissions or execution. R's first complete composed four-vCPU KVM
round remains pending; no legacy split-pipeline running count is reused.

Tests: three bitfield regressions, three wrapper regressions and 25 existing
entry tests pass. The bitfield regression fails with the previous generator.
A Clang-generated x86-64 bitfield fixture confirms the register prototype;
its generated entry assembles with LLVM. Two discovery/ownership regression
scripts also pass. Raw logs include rejected shapes and later compiler results.

Canonical manifest unchanged: **1,605 candidates**, 1,113 single-source and
482 shared/unresolved, median two members and maximum 769; **1,001 assigned
ops tables**, 999 typed; **17,083 typed imports**, 213 unresolved;
**584/1,031 BusyBox functions assigned**. Field publication stays at
**9,708 rows: 6,444 owner candidates, 2,390 ambiguous, 874 without writers**.
All type-version hashes remain unchanged. Candidate ownership is not proof
of alias exclusion, lifetime or synchronization.

Raw: `results/m3-bitfield-abi-20261005/` (`before.json`, `after.json`,
`prepared.json`, `codegen.json`, `inputs.json`, test/compiler logs and the
automatic `rerun.py`). Temporary prepared IR was deleted; the object is under
the reused `.build/m3-unified-btf/objects/`.
Arena compatibility provides isolation, not verification.
