# SC: whole-image target sets

| Rule | Functions newly admitted | Differential test |
| --- | --- | --- |
| Paired registration values and nested initializers (`6997d0bb`) | No new credit in completed frozen M2 comparison; WK pending | Compiler controls only; no new execution claim |
| Single-target direct calls without storage encoding | Pending next full WK run; canonical resolved-call count unchanged | Existing compiler controls pass; no new closure fixture |
| Typed record-array indexing retains the actual member | Pending next full WK run | Existing index control selects `methods.second`, excluding `methods.first` |
| Read-only callback arrays: verified initializer set and dispatch | Pending next full WK run | Compiler controls pass; source differential pending admission |

Whole-image lowering and LLVM verification pass: 602 static calls, 374 typed
bindings, 28 indirect calls lowered (seven more), 3,440 unresolved or unsupported; typed
field entries increase from 1,557 to 1,561. Six read-only callback arrays are
encoded. Their 63 member edges include the initramfs state dispatch; each
member is checked against its source BTF prototype and each call ABI.
Private arrays require LLVM to prove no stores or address escape. Table
encoding also requires every reader to use the supported representation.
These are compiler counts, not
stock-verifier admissions. Unattributed writes, unavailable effects and
unresolved registration values still keep canonical field sets open.

WK already invokes the static/indirect passes before extracting function units.
Acceptance uses its next full barrier table and closure-complete count.
Raw: `results/sc-whole-image-singleton-20261007.tar.gz`, members `lower.log`,
`bindings.json`, `controls.log`, `controls/indexed_fixture.json`,
`controls/escape_fixture-bindings.json` and `controls/graph.json` under the run
prefix. The compiler source and control assertions are committed together.

Read-only array evidence: `results/sc-readonly-tables-20261007.tar.gz`, members
`bindings.json`, `tables.json`, `lower.log`, `controls.log`,
`static-controls.log`, `controls/fixture-bindings.json`,
`controls/escape_fixture-bindings.json`, `controls/open_fixture.json`,
`compiler.txt`, `commands.json` and `pass.so` under the run prefix.
Both control suites and the whole-image LLVM verifier pass. No new closure
fixture, KVM execution or admission is claimed.
