# Global pointer contracts, 2026-10-11

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve formal address spaces and independent entry restrictions | WK pending; 24 unsafe contract admissions corrected; matching per-CPU pass admits | Actual canonical `__acpi_release_global_lock`: 4,096 separate-native pairs + 32 four-CPU rounds match |
| Refuse modeled lifetime erasure through writable globals | WK pending; two unsafe publications corrected; two read-only borrows retained | Same differential on pushed canonical Clang abcf8e9b6: zero result/effect/outside/error differences; 8,192 concurrent calls per arm |

Raw **`results/u-qualified-arguments-20261011/`**, compressed and retained.
[Every case/message](qualified-arguments-20261011-verdicts.csv),
[identities](qualified-arguments-20261011-identities.csv),
[differential counts](qualified-arguments-20261011-differential.csv).
All safety controls load only; **no unsafe program executes**. Actual program BTF
loads and globals are independently checked. Canonical inputs stay in place.

Correct formal TYPE_TAGs initially admit 24 wrong-space/unmodeled RCU calls on
canonical-config Clang c6e040983 and GCC #27. Pushed **9613b4be0** produces
**9 admit / 25 reject** in 34 cases on GCC #28 and canonical Clang: eight ordinary
contracts remain; 16 wrong-space calls reject `arg#0 has incompatible address
space`; eight RCU formals reject `arg#0 RCU pointer requires a modeled global
lifetime`. An actual per-CPU template passes its qualified global, but direct
reading rejects. Native-tag primitive fields give **4 / 11** in 15 cases.

Canonical Clang 9613b4be0 then admits live RCU and acquired-reference publication
through a trusted global into ordinary `task_struct.last_wakee`, despite direct
stores rejecting `RCU lifetime would escape through ordinary field` and
`acquired reference needs ownership transfer`. Independent callee verification
has erased lifetime. Pushed **abcf8e9b6** refuses writable global contracts that
would erase reference, RCU, allocation or non-owning facts. Both calls now reject
`arg#1 modeled lifetime cannot be erased at global call`; untrusted read-only
borrows remain admitted. GCC #29 and the exact canonical-config Clang image both
pass: lifetime **2 / 4**, argument **9 / 25**; Clang primitive **4 / 11**.
**55 Clang cases: 15 admit / 40 reject**. [Image build/queue CSV](../../archive/history/wk-runs/wk-typed-store-image-abcf8e9b6.md): configuration delta empty, no private fixture, WK refresh queued. No annotation (+0, total 1), read promotion, policy hook, representation or budget change.

Intermediate raw attempts are retained: `lifetime-before/parent-before` validly
admit RCU-protected destinations; `wakee-before/reference-before` expose the gap.
`expanded-before/final` have two pre-verifier EINVALs from zero authority count
with a nonzero table pointer. Corrected `borrow-before/fixed` zero both. The
failed `final` expectation proves no verifier refusal for malformed loads.
Saved messages were re-extracted to include read-only-write diagnostics.

The separate-native differential matches on GCC #28/#29 and both production
Clang images. Its real five-instruction atomic body has no image-local KOperation
IDs and tests ordinary bounded global memory, not scoped/qualified execution or
native-fault/probe-zero equivalence. Writable-global lifetime transfer, nullable
phases and remote/dynamic/allocation producers remain open. WK alone measures
whole-image gain; historical remote-offset regressions remain open.
