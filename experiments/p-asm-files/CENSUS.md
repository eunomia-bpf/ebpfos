# Configured-image functions without IR bodies

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Canonical BusyBox image: `20261006-2d3e88d9f`, Linux `2d3e88d9f`, LLVM 18.1.3.

The read-only C++ census covers all 497 missing bodies in the original 21,462-function M2 denominator. 69 have matching assembled-object source candidates. The lane started with 66 assembled-source matches and 54 decoded but unattributed extents; their 120 rows remain ranked below by the number of original-IR image closures that reach each body. Counts overlap. Inline-assembly callers are reported separately because M2's headline graph does not include those edges. Intrinsic memory operations also do not add ordinary C call edges.

The 374 `__SCT__*` entries belong to lane SC. Under `docs/design.md` (commit `3ccb12e3`) they compile to typed runtime bindings; their trampoline bytes are not assembly bodies to lift. They remain in the raw 497-row census for denominator accounting and are excluded from the lane ranking below. Two explicit IR aliases (`cpu_show_ghostwrite`, `sched_clock_noinstr`) and the one zero-size extent are also accounted separately.

LLVM MC identifies 47 of the originally unattributed extents as weak module-assembly aliases of an existing C IR definition. Each alias and its target have exactly the same address and size in the saved image. These are additional names for existing code, not 47 distinct assembly implementations. They remain explicit rows and are not inferred admitted. LLVM MC also identifies 4 non-trampoline module-assembly labels; three in `arch/x86/kernel/alternative.c` have reconstructed object bytes matching the saved image. `int3_selftest_asm` needs its exception context; `int3_selftest_callee` and `nop_func` are plain computation. Neither a label nor an assignment supplies a calling convention.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/p-asm-files-20261007/`, `results/p-asm-attribution-20261007/census-with-module.json`.

[Full technical record and rounds](../../docs/history/2026-10-10-p-asm-files-rounds.md#census).
