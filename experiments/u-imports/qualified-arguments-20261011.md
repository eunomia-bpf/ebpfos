# Global pointer contracts, 2026-10-11

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Preserve qualified formal address spaces and independent entry restrictions | WK pending; no canonical gain claimed. 24 unsafe admissions corrected; matching per-CPU pass admits | Canonical `__acpi_release_global_lock`: 4,096 separate-native pairs + 32 four-CPU rounds match on GCC #28 and canonical Clang 9613b4be0 |
| Refuse modeled lifetime erasure through writable global contracts | WK pending. Two unsafe publication admissions corrected; two read-only borrows retained | Same actual canonical atomic body: 4,096 pairs + 32 four-CPU rounds match on GCC #29; 8,192 concurrent calls per arm, zero result/effect/outside/error differences |

Raw: **`results/u-qualified-arguments-20261011/`**, compressed and retained.
[Every case/message](qualified-arguments-20261011-verdicts.csv),
[identities](qualified-arguments-20261011-identities.csv),
[differential counts](qualified-arguments-20261011-differential.csv).
All safety controls load only; **no unsafe program executes**. Program BTF loads
and the actual global prototypes are independently checked.

Correct formal TYPE_TAGs on struct/int/void originally admit 24 wrong-space or
unmodeled RCU calls, reproduced on canonical-config Clang c6e040983 and GCC #27.
L1 **9613b4be0** gives **9 admit / 25 reject** in 34 cases on GCC #28 and the
canonical-config production Clang image: eight ordinary contracts survive,
16 wrong-space calls reject `arg#0 has incompatible address space`, eight RCU
formals reject `arg#0 RCU pointer requires a modeled global lifetime`.
The actual original-area pointer passes an untrusted per-CPU global; its direct
read rejects `access percpu memory`. The production native-tag primitive-field
replay also passes **4 admit / 11 reject** in 15 cases.

A further canonical-Clang 9613b4be0 control finds live RCU and acquired-reference
pointers passed to a trusted global writer and stored into ordinary
`task_struct.last_wakee`. Both admit despite their direct stores rejecting
`RCU lifetime would escape through ordinary field` and
`acquired reference needs ownership transfer`. The caller then exits RCU or
releases its reference. The independent callee contract has erased lifetime.
**Pushed L1 abcf8e9b6** conservatively refuses writable global contracts that
would erase reference, RCU, allocation or non-owning facts. GCC #29 gives
**2 admit / 4 reject** in the corrected six-case control: global publications
reject `arg#1 modeled lifetime cannot be erased at global call`; two untrusted
read-only borrows admit. The 34-case argument matrix stays **9 / 25**.
This adds obligations; it does not model transfer across independently checked
writable globals. Canonical Clang image preparation/replay for this second repair
is pending. No new policy hook, representation, budget, trust, read promotion or
annotation: **+0 annotations (total 1)**.

Saved intermediate attempts remain evidence: `lifetime-before` and
`lifetime-parent-before` target RCU-protected fields and validly admit;
`lifetime-wakee-before` and `lifetime-reference-before` expose the real ordinary
field gap. `lifetime-expanded-before` and `lifetime-final` have two read-only
pre-verifier EINVALs because zero authority count had a nonzero authority pointer.
Corrected `lifetime-borrow-before/fixed` sets both to zero and tests all six
contracts. The failed expectation in `lifetime-final` proves no verifier refusal
for those two malformed loads.

The differential uses the actual five-instruction canonical atomic body with no
image-local KOperation IDs. It tests ordinary bounded global memory, not execution
of scoped/qualified pointers or native-fault/probe-zero equivalence. Construction,
publication, linked/deleted phases and general Linux lifetime remain open.
WK alone measures whole-image gain; historical remote-offset regressions remain
open. No U whole-image batch or canonical asset copy occurred.
