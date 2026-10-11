# Qualified global arguments, 2026-10-11

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve user/per-CPU restrictions in global argument decoding, caller checks and independent entry states; refuse unmodeled RCU formals | WK pending; no canonical gain claimed. 24 unsafe contract admissions corrected; matching per-CPU pass now admits, direct template read rejects | Canonical `__acpi_release_global_lock`: 4,096 separate-native pairs and 32 four-CPU rounds match; 8,192 concurrent calls per arm, zero result/effect/outside/error differences |

Raw: **`results/u-qualified-arguments-20261011/`**, compressed and retained.
[Every verifier message](qualified-arguments-20261011-verdicts.csv),
[identities](qualified-arguments-20261011-identities.csv),
[differential counts](qualified-arguments-20261011-differential.csv).
The 32-case counterexample admits in both actual canonical-config Clang c6e040983
and the separate GCC #27 diagnostic image: a correctly tagged formal silently
becomes ordinary memory, accepting an ordinary task pointer. **None executes.**
The Clang expanded control also rejects both matching per-CPU calls because
their formal loses its address space. Program BTF loads successfully throughout.

Pushed L1 **`9613b4be0`**, GCC #28, fixes the same-config diagnostic pair:
**9 admit / 25 reject** in 34 cases. Eight ordinary contracts remain; 16
wrong-space calls reject `arg#0 has incompatible address space`, eight RCU
formals reject `arg#0 RCU pointer requires a modeled global lifetime`.
The actual original-area pointer passes a matching untrusted per-CPU global;
its direct read rejects `access percpu memory`. No new trust, read promotion,
annotation, budget, policy hook or memory representation is added. Annotations
**+0 (total 1)**. Canonical Clang production-image replay remains pending.

The differential reuses the real canonical five-instruction atomic body,
without image-local KOperation IDs. It exercises an ordinary bounded global
memory contract; it does not execute qualified, invalid or expired pointers,
prove phase/lifetime obligations, or resolve native fault/probe-zero differences.
WK's old-plugin `111520Z` loss of `tk_xtime_add` is diagnostic; the production
subtraction rule remains present. Historical remote-offset regressions remain
open. No U whole-image batch or canonical asset copy occurred.
