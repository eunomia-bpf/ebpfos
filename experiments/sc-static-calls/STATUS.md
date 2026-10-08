# SC: whole-image call target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Static bindings, registrations and typed initializer/store sets | Pending WK | Compiler controls pass; execution pending |
| Read-only arrays and private callback storage | Pending WK | Compiler controls pass; execution pending |
| Constant callbacks through defined wrappers | Pending WK | Compiler controls and canonical LLVM verification pass; execution pending |
| Diagnose open indirect calls before BPF code generation | 0 credited | Saved WK IR checks pass; no new execution |
| Exact immutable ops objects; dispatch for closed conditional callback inputs | 0 credited; next WK pending | Compiler controls and canonical LLVM verification pass; differential execution pending |

Latest rules: seven immutable-record calls and two finite-callback calls;
**no new core callers or helpers**. Canonical totals: 214 specialized calls /
155 variants / 61 source helpers, 36 indirect calls lowered, 3,467 unresolved
or unsupported sites including copied bodies. All 1,561 field target sets and
closed/encoded flags are unchanged; all previous original callers remain
specialized. Folded readers retain their initializer-owner dependencies.

Acceptance awaits WK's next full barrier table and closure-complete count;
its current reference is 1,056 admitted / 989 closure-complete. No new KVM run
or closure fixture. The [ranked queue](PRIORITY.md) uses the current CORE.md:
dynamic program values, static APIC updates, clocksource reads and core ops
methods remain the priority. The new rules do not close those effect sets.

Raw: `results/sc-immutable-ops-20261008.tar.gz`: `summary.json`, `bindings.json`,
`lower-result.json`, `interrupted-lower-result.json`, compiler/control logs,
`pass.so`, `census.so`, `subprograms.so`, `controls/`, `static-controls/`.
The interrupted check was killed; its retry passed. Canonical IR/BTF/images
are referenced, not copied. Earlier diagnostics:
`results/sc-callx-20261008.tar.gz`; current ranking:
`results/sc-call-priority-current-20261008.tar.gz`.
